"""Character owner 的原计划阶段提交；模型调度仍使用后续同槽驱动。"""
import math
import json
from app.character_agent.models.cognition_proposal import CognitionProposal
from app.character_agent.models.typed_cognition import (
    ScoreCalibration, ScoreProposal, ScoreRequest, TYPED_LAYA_PROPOSALS, TYPED_LAYA_REQUESTS,
)
from .cognition_frame import freeze_fields, validate_cognition_contract
from .cognition_admission import CharacterCognitionProgress, _digest


class CharacterCognitionCoordinator:
    def __init__(self, *, runtime, admissions, attention_owner, ordinary_attention_profile_revision=None):
        if runtime._session_store is not admissions.store:
            raise ValueError('cognition_session_store_mismatch')
        if attention_owner.store is not admissions.store:
            raise ValueError('cognition_attention_store_mismatch')
        self.runtime, self.admissions, self.attention_owner = runtime, admissions, attention_owner
        self.ordinary_attention_profile_revision = ordinary_attention_profile_revision

    def _l2_attention(self, progress):
        ref = progress.frame.get('l2_attention_reservation_ref')
        if progress.stage != 'l2' or ref is None:
            return None
        reservation = self.attention_owner.read_reservation(progress.actor_id, f'{progress.child_key}/l2')
        if reservation is None or reservation['receipt_id'] != ref or reservation['task_class'] != 'l2_full':
            raise ValueError('cognition_l2_attention_reservation_invalid')
        return reservation

    def validate_l2_attention_pending(self, progress, *, now):
        reservation = self._l2_attention(progress)
        if reservation is None:
            return None
        policy = self.attention_owner.resource_policy
        if policy is None or reservation['policy_revision'] != policy.policy_revision:
            raise ValueError('attention_policy_revision_stale')
        if reservation['status'] != 'admitted' or now >= reservation['expires_at']:
            raise ValueError('cognition_l2_attention_reservation_inactive')
        return reservation

    def release_l2_attention(self, progress, *, reason, now):
        if progress is None:
            return
        reservation = self._l2_attention(progress)
        if reservation is not None and reservation['status'] == 'admitted':
            self.attention_owner.release(
                actor_id=progress.actor_id, job_id=reservation['job_id'],
                expected_revision=reservation['revision'],
                reason='expired' if now >= reservation['expires_at'] else reason, now=now,
            )

    def _deep_attention_reservation_rejection(self, job, *, now):
        if not job.attention_reservation_ref:
            return 'deep_cognition_attention_reservation_missing'
        self.attention_owner.recover(actor_id=job.actor_id, now=now)
        reservation = self.attention_owner.read_reservation(job.actor_id, job.job_id)
        if reservation is None:
            return 'deep_cognition_attention_reservation_missing'
        if (
            reservation['receipt_id'] != job.attention_reservation_ref
            or reservation['source_ref'] not in job.source_refs
            or reservation['task_class'] != 'deep_reasoning'
            or job.expires_at > reservation['expires_at']
            or (reservation['test_only'] and self.attention_owner.test_bootstrap_policy is None)
            or (reservation['status'] == 'admitted_test_only' and not reservation['test_only'])
        ):
            return 'deep_cognition_attention_reservation_invalid'
        if reservation['status'] == 'cancelled':
            return 'deep_cognition_attention_reservation_cancelled'
        if (reservation['status'] == 'expired' or now >= job.expires_at
                or now >= reservation['expires_at']):
            return 'deep_cognition_attention_reservation_expired'
        if reservation['cancel_generation'] != job.cancel_generation:
            return 'deep_cognition_attention_reservation_cancelled'
        if reservation['status'] not in {'admitted', 'admitted_test_only', 'partial'}:
            return 'deep_cognition_attention_reservation_inactive'
        return None

    def _validate_deep_attention_reservation(self, job, *, now):
        reason = self._deep_attention_reservation_rejection(job, now=now)
        if reason is not None:
            raise ValueError(reason)

    def _settle_deep_attention(self, job, progress, *, outcome, now):
        reservation = self.attention_owner.read_reservation(job.actor_id, job.job_id)
        if reservation is None:
            raise ValueError('deep_cognition_attention_reservation_missing')
        child_key = progress['child_key'] if isinstance(progress, dict) else progress.child_key
        revision = progress['revision'] if isinstance(progress, dict) else progress.revision
        self.attention_owner.settle(
            actor_id=job.actor_id, job_id=job.job_id,
            expected_revision=reservation['revision'], outcome=outcome,
            work_receipt_ref=f'{child_key}/progress:{revision}', now=now,
        )

    def _release_deep_attention(self, job, *, reason, now):
        self.attention_owner.recover(actor_id=job.actor_id, now=now)
        reservation = self.attention_owner.read_reservation(job.actor_id, job.job_id)
        if reservation is None:
            raise ValueError('deep_cognition_attention_reservation_missing')
        if reservation['status'] in {'completed', 'cancelled', 'expired', 'failed', 'stale'}:
            if reservation['status'] == reason or reservation['status'] == 'expired':
                return reservation
            raise ValueError('deep_cognition_attention_reservation_terminal')
        return self.attention_owner.release(
            actor_id=job.actor_id, job_id=job.job_id,
            expected_revision=reservation['revision'], reason=reason, now=now,
        )

    def validate_deep_provider_pending(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress is None or progress.stage != 'goal_proposal' or progress.status != 'provider_pending':
            raise ValueError('deep_cognition_provider_not_pending')
        workflow = progress.frame.get('deep_workflow')
        if workflow is None:
            return None
        from app.character_agent.models.deep_cognition import DeepCognitionJob

        job = DeepCognitionJob.model_validate_json(json.dumps(workflow['job']))
        with self.admissions.store.transaction():
            reason = self._deep_attention_reservation_rejection(job, now=now)
            if reason is None:
                return None
            status = 'cancelled' if reason.endswith('_cancelled') else 'failed'
            self.terminate_goal_proposal(
                key, activation=activation, now=now, status=status, reason=reason,
            )
            return status

    def _entry(self, key, activation, now):
        self.admissions._owner()
        entry = self.admissions.read(key)
        if entry is None:
            raise ValueError('cognition_admission_missing')
        if (activation is None or activation.actor_id != entry.actor_id
                or not self.runtime.activation_is_current(activation.lock_ref, activation.token)):
            raise ValueError('cognition_activation_invalid')
        if not math.isfinite(now) or now >= entry.expires_at:
            raise ValueError('cognition_admission_expired')
        self.admissions._validate_source(entry)
        # Admission pins are checked again at every stage boundary. This keeps
        # a persisted request from crossing into a newer envelope or policy.
        progress = self.admissions.read_progress(key)
        if progress is not None:
            validate_cognition_contract(progress.frame)
            self.admissions._validate_contract_source_pins(progress.frame, entry.source_pins)
        if entry.source_kind not in {'ingest_siming_output', 'run_background_cognition_tick', 'goal_proposal_trigger'}:
            raise ValueError('cognition_entry_source_not_supported')
        return entry

    def prepare_goal_proposal(self, key, *, activation, now):
        """Freeze a lawful goal proposal request; provider execution stays outside the owner lock."""
        entry = self._entry(key, activation, now)
        if entry.source_kind != 'goal_proposal_trigger':
            raise ValueError('cognition_goal_proposal_source_required')
        from app.character_agent.gateway.goal_proposal import GoalProposalContext
        context = GoalProposalContext.model_validate(entry.payload.get('context'))
        if context.actor_id != entry.actor_id or context.trigger_source_ref not in entry.payload.get('evidence_refs', []):
            raise ValueError('cognition_goal_proposal_source_mismatch')
        self._validate_goal_proposal_source(entry, context, now=now)
        progress = self.admissions.read_progress(key)
        if progress is not None:
            if progress.stage != 'goal_proposal' or progress.status != 'provider_pending':
                raise ValueError('cognition_goal_proposal_progress_conflict')
            return progress
        gateway = getattr(self.runtime._l3, '_gateway', None)
        if gateway is None:
            raise ValueError('cognition_goal_proposal_gateway_missing')
        deep_job_payload = entry.payload.get('deep_cognition_job')
        if deep_job_payload is not None:
            from app.character_agent.models.deep_cognition import DeepCognitionJob

            job = DeepCognitionJob.model_validate_json(json.dumps(deep_job_payload))
            actor_pin = dict(self.runtime._capture_cognition_pin(entry.actor_id))
            if (job.actor_id != entry.actor_id or tuple(job.source_refs) != tuple(context.evidence_refs)
                    or job.base_read_set != actor_pin or job.created_at > now
                    or now >= job.expires_at or job.expires_at > min(entry.expires_at, context.expires_at)
                    or job.cancel_generation != 0):
                raise ValueError('deep_cognition_job_stale')
            self._validate_deep_attention_reservation(job, now=now)
            request = gateway.prepare_deep_cognition_request(
                job, model_role='ordinary', round_history=(),
            )
            request_json = gateway.freeze_prepared_request(request).decode('utf-8')
            frame = self._goal_proposal_frame(entry, context)
            frame.update(
                actor_pin=[list(pair) for pair in sorted(actor_pin.items())],
                deep_workflow=dict(job=job.model_dump(mode='json'), model_calls=0,
                    tool_calls=0, round_history=[]),
            )
            return self.admissions.advance_progress(key=key, expected_revision=0, stage='goal_proposal',
                status='provider_pending', frame=frame, request_json=request_json, now=now)
        request = gateway.prepare_run_request(
            task_kind='l3_planning', context=context.model_dump(mode='json'),
            route_override='online_default', output_contract='goal_proposal:v1')
        request_json = gateway.freeze_prepared_request(request).decode('utf-8')
        frame = self._goal_proposal_frame(entry, context)
        frame['actor_pin'] = [list(pair) for pair in self.runtime._capture_cognition_pin(entry.actor_id)]
        return self.admissions.advance_progress(key=key, expected_revision=0, stage='goal_proposal',
            status='provider_pending', frame=frame, request_json=request_json, now=now)

    @staticmethod
    def _goal_proposal_frame(entry, context):
        return dict(actor_id=entry.actor_id, stage='goal_proposal', source_kind=entry.source_kind,
            producer_ts=entry.producer_ts, source_pins=entry.source_pins,
            request_id=context.request_id, trigger_kind=context.trigger_kind,
            trigger_source_ref=context.trigger_source_ref,
            turn_id=context.frame.turn_id,
            capability_envelope=context.capability_envelope.model_dump(mode='json'),
            cognition_policy=context.cognition_policy.model_dump(mode='json'),
            envelope_digest=context.capability_envelope.envelope_digest,
            policy_digest=context.cognition_policy.policy_digest)

    def _validate_goal_proposal_source(self, entry, context, *, now):
        if context.actor_id != entry.actor_id or context.trigger_source_ref not in entry.payload.get('evidence_refs', []):
            raise ValueError('cognition_goal_proposal_source_mismatch')
        if now >= context.expires_at:
            raise ValueError('cognition_goal_proposal_expired')
        source_reader = getattr(self.admissions.store, 'read_event', None)
        if not callable(source_reader):
            raise ValueError('cognition_goal_proposal_source_unreadable')
        source = source_reader(entry.actor_id, event_id=context.trigger_source_ref)
        source_payload = source.get('payload') if isinstance(source, dict) else None
        source_contract = source_payload.get('goal_proposal_trigger') if isinstance(source_payload, dict) else None
        allowed_trigger_kinds = {
            'repeated_failure', 'phase_change', 'context_conflict', 'goal_conflict',
            'complex_information_failure', 'high_risk_information_failure',
            'persistent_information_failure',
        }
        if (not isinstance(source_contract, dict)
                or source_contract.get('eligible') is not True
                or source_contract.get('trigger_kind') not in allowed_trigger_kinds
                or source_contract.get('trigger_kind') != context.trigger_kind
                or source_contract.get('frame_digest') != context.frame.frame_digest
                or source_contract.get('goal_revision') != context.goal_revision):
            raise ValueError('cognition_goal_proposal_source_mismatch')

    def accept_goal_proposal_result(self, key, *, activation, now, output):
        """Persist validated provider output before the resumable goal owner commit."""
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress is None or progress.stage != 'goal_proposal':
            raise ValueError('cognition_goal_proposal_provider_not_pending')
        workflow = progress.frame.get('deep_workflow')
        turn = output.get('turn')
        if workflow is not None and isinstance(turn, dict):
            round_id = turn.get('round_id')
            accepted_rounds = workflow.get('accepted_round_digests', {})
            if isinstance(round_id, str) and round_id in accepted_rounds:
                if accepted_rounds[round_id] != _digest(output):
                    raise ValueError('cognition_progress_completion_conflict')
                return progress
        if progress.status == 'result_ready':
            if progress.completion != {'output': output}:
                raise ValueError('cognition_progress_completion_conflict')
            return progress
        if progress.status != 'provider_pending' or not progress.request_json:
            raise ValueError('cognition_goal_proposal_provider_not_pending')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        from app.character_agent.gateway.goal_proposal import GoalProposalContext, validate_proposal_output
        context = GoalProposalContext.model_validate(entry.payload.get('context'))
        self._validate_goal_proposal_source(entry, context, now=now)
        if progress.frame.get('deep_workflow') is not None:
            from app.character_agent.models.deep_cognition import DeepCognitionJob

            job = DeepCognitionJob.model_validate_json(
                json.dumps(progress.frame['deep_workflow']['job']),
            )
            with self.admissions.store.transaction():
                try:
                    self._validate_provider_pin(entry.actor_id, progress.frame)
                except ValueError as error:
                    return self.terminate_goal_proposal(
                        key, activation=activation, now=now,
                        status='stale', reason=str(error),
                    )
                reason = self._deep_attention_reservation_rejection(job, now=now)
                if reason is not None:
                    status = 'cancelled' if reason.endswith('_cancelled') else 'failed'
                    return self.terminate_goal_proposal(
                        key, activation=activation, now=now, status=status, reason=reason,
                    )
                return self._accept_deep_cognition_round(
                    entry, progress, activation=activation, now=now, context=context, output=output,
                )
        validated = validate_proposal_output(output, context.evidence_refs)
        return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
            stage='goal_proposal', status='result_ready', frame=progress.frame,
            completion={'output': validated}, request_json=progress.request_json, now=now)

    def _accept_deep_cognition_round(self, entry, progress, *, activation, now, context, output):
        from app.character_agent.gateway.model_gateway import CharacterModelGateway
        from app.character_agent.models.deep_cognition import (
            DeepCognitionJob,
            DeepCognitionTurnResult,
            DeepModelCallEvidence,
        )

        if set(output) != {'turn', 'model_evidence'}:
            raise ValueError('deep_cognition_provider_result_invalid')
        workflow = dict(progress.frame['deep_workflow'])
        job = DeepCognitionJob.model_validate_json(json.dumps(workflow['job']))
        turn = DeepCognitionTurnResult.model_validate_json(json.dumps(output['turn']))
        evidence = DeepModelCallEvidence.model_validate_json(json.dumps(output['model_evidence']))
        turn.validate_for(job)
        role_config = job.ordinary_model if turn.model_role == 'ordinary' else job.deep_model
        request = json.loads(progress.request_json)
        if (request.get('context', {}).get('model_role') != turn.model_role
                or request.get('context', {}).get('round_id') != turn.round_id
                or evidence.role != turn.model_role
                or evidence.requested_provider_kind != role_config.provider_kind
                or evidence.requested_model_ref != role_config.model_ref
                or evidence.requested_reasoning_effort != role_config.reasoning_effort
                or evidence.call_provider_kind != role_config.provider_kind
                or evidence.submitted_model_ref != role_config.model_ref
                or not evidence.transport_succeeded):
            raise ValueError('deep_cognition_model_evidence_mismatch')
        model_calls = int(workflow['model_calls']) + 1
        if model_calls > job.budget.max_model_calls:
            raise ValueError('deep_cognition_model_budget_exceeded')
        previous_history = list(workflow['round_history'])
        prior_output_tokens = 0
        for item in previous_history:
            prior_evidence = item.get('model_evidence')
            tokens = prior_evidence.get('usage_output_tokens') if isinstance(prior_evidence, dict) else None
            if type(tokens) is not int or tokens < 0:
                raise ValueError('deep_cognition_output_usage_history_invalid')
            prior_output_tokens += tokens
        history_call_ids = {
            call_id
            for item in previous_history
            for call_id in item.get('tool_call_ids', [])
        }
        tool_calls = list(turn.tool_calls)
        round_record = dict(
            model_role=turn.model_role,
            analysis_summary=turn.analysis_summary,
            tool_call_ids=[call.call_id for call in tool_calls],
            tool_results=[],
            model_evidence=evidence.model_dump(mode='json'),
        )
        history = [*previous_history, round_record]
        accepted_rounds = dict(workflow.get('accepted_round_digests', {}))
        accepted_rounds[turn.round_id] = _digest(output)
        workflow.update(model_calls=model_calls, round_history=history,
                        accepted_round_digests=accepted_rounds)
        frame = dict(progress.frame, deep_workflow=workflow)

        def finish_partial(reason):
            partial = dict(
                source_refs=list(job.source_refs),
                round_id=turn.round_id,
                model_role=turn.model_role,
                analysis_summary=turn.analysis_summary,
            )
            saved = self.admissions.advance_progress(
                key=entry.child_key, expected_revision=progress.revision,
                stage='goal_proposal', status='result_ready', frame=frame,
                completion={'partial': partial, 'model_evidence': evidence.model_dump(mode='json')},
                request_json=progress.request_json, now=now,
            )
            if saved is not None:
                self._settle_deep_attention(job, saved, outcome='partial', now=now)
            return self.terminate_goal_proposal(
                entry.child_key, activation=activation, now=now,
                status='failed', reason=reason,
            ) if saved is not None else saved

        usage_output_tokens = evidence.usage_output_tokens
        requested_output_tokens = request.get('policy', {}).get('max_tokens')
        if usage_output_tokens is None:
            return finish_partial('deep_cognition_output_usage_unavailable')
        total_output_tokens = prior_output_tokens + usage_output_tokens
        if (type(requested_output_tokens) is not int
                or usage_output_tokens > requested_output_tokens
                or total_output_tokens > job.budget.max_output_tokens):
            return finish_partial('deep_cognition_output_budget_exhausted')

        if workflow['tool_calls'] + len(tool_calls) > job.budget.max_tool_calls:
            return finish_partial('deep_cognition_tool_budget_exhausted')
        if history_call_ids.intersection(call.call_id for call in tool_calls):
            raise ValueError('deep_cognition_tool_call_reused')
        tool_results = self._read_deep_tools(job, tool_calls)
        history[-1] = dict(round_record, tool_results=tool_results)
        workflow.update(
            tool_calls=workflow['tool_calls'] + len(tool_calls),
            round_history=history,
        )
        frame = dict(progress.frame, deep_workflow=workflow)
        if turn.status == 'final' and not tool_calls:
            return self.admissions.advance_progress(
                key=entry.child_key, expected_revision=progress.revision,
                stage='goal_proposal', status='result_ready', frame=frame,
                completion={
                    'deep_proposal': turn.proposal.model_dump(mode='json'),
                    'model_evidence': evidence.model_dump(mode='json'),
                }, request_json=progress.request_json, now=now,
            )
        if total_output_tokens == job.budget.max_output_tokens:
            return finish_partial('deep_cognition_output_budget_exhausted')
        next_role = 'deep' if turn.model_role == 'ordinary' or tool_calls else None
        if next_role is None or model_calls >= job.budget.max_model_calls:
            partial = self.admissions.advance_progress(
                key=entry.child_key, expected_revision=progress.revision,
                stage='goal_proposal', status='result_ready', frame=frame,
                completion={
                    'partial': turn.model_copy(update={'status': 'partial', 'proposal': None}).model_dump(mode='json'),
                    'model_evidence': evidence.model_dump(mode='json'),
                }, request_json=progress.request_json, now=now,
            )
            if partial is not None:
                self._settle_deep_attention(job, partial, outcome='partial', now=now)
            return self.terminate_goal_proposal(
                entry.child_key, activation=activation, now=now,
                status='failed', reason='deep_cognition_partial_budget_exhausted',
            ) if partial is not None else partial
        gateway = getattr(self.runtime._l3, '_gateway', None)
        if not isinstance(gateway, CharacterModelGateway):
            raise ValueError('deep_cognition_gateway_missing')
        next_request = gateway.prepare_deep_cognition_request(
            job, model_role=next_role, round_history=tuple(history),
        )
        request_json = gateway.freeze_prepared_request(next_request).decode('utf-8')
        next_progress = self.admissions.advance_progress(
            key=entry.child_key, expected_revision=progress.revision,
            stage='goal_proposal', status='provider_pending', frame=frame,
            request_json=request_json, now=now,
        )
        if next_progress is not None:
            self._settle_deep_attention(job, next_progress, outcome='partial', now=now)
        return next_progress

    @staticmethod
    def _read_deep_tools(job, tool_calls):
        context = json.loads(job.frozen_context_json)
        evidence_by_ref = context.get('evidence_by_ref', {})
        results = []
        for call in tool_calls:
            call.validate_for(job.allowed_tools)
            if call.tool_id == 'read_frozen_evidence':
                if set(call.arguments) != {'evidence_ref'}:
                    raise ValueError('deep_cognition_tool_arguments_invalid')
                evidence_ref = call.arguments['evidence_ref']
                if evidence_ref not in job.source_refs or evidence_ref not in evidence_by_ref:
                    raise ValueError('deep_cognition_tool_evidence_unavailable')
                results.append(dict(call_id=call.call_id, tool_id=call.tool_id,
                    evidence_refs=[evidence_ref], result=evidence_by_ref[evidence_ref]))
            elif call.tool_id == 'read_frozen_goal_history':
                if call.arguments:
                    raise ValueError('deep_cognition_tool_arguments_invalid')
                history = context.get('goal_state_history')
                if history is None and isinstance(context.get('context'), dict):
                    history = context['context'].get('goal_state_history')
                if not isinstance(history, list):
                    raise ValueError('deep_cognition_tool_evidence_unavailable')
                results.append(dict(call_id=call.call_id, tool_id=call.tool_id,
                    evidence_refs=[], result=history))
        return results

    def accept_goal_proposal(self, key, *, activation, now):
        """Accept one frozen slow result through the original Character goal owner."""
        self.admissions._owner()
        entry = self.admissions.read(key)
        if entry is None:
            raise ValueError('cognition_admission_missing')
        if (activation is None or activation.actor_id != entry.actor_id
                or not self.runtime.activation_is_current(activation.lock_ref, activation.token)):
            raise ValueError('cognition_activation_invalid')
        progress = self.admissions.read_progress(key)
        if progress is None or progress.stage != 'goal_proposal':
            raise ValueError('cognition_goal_proposal_result_not_ready')
        if progress.status in {'completed', 'stale', 'cancelled', 'failed'}:
            terminal = self.admissions.store.read_receipt(entry.actor_id, kind='cognition_goal_terminal', key=key)
            if terminal is None:
                raise ValueError('cognition_goal_proposal_terminal_missing')
            return {'terminal': terminal, 'progress': progress}
        entry = self._entry(key, activation, now)
        if progress.status != 'result_ready':
            raise ValueError('cognition_goal_proposal_result_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        if not progress.request_json or not progress.completion or 'output' not in progress.completion:
            if not progress.request_json or not progress.completion or 'deep_proposal' not in progress.completion:
                raise ValueError('cognition_goal_proposal_completion_invalid')
        from app.character_agent.gateway.goal_proposal import GoalProposalContext
        context = GoalProposalContext.model_validate(entry.payload.get('context'))
        self._validate_goal_proposal_source(entry, context, now=now)
        if 'deep_proposal' in progress.completion:
            from app.character_agent.models.deep_cognition import DeepCognitionJob

            job = DeepCognitionJob.model_validate_json(
                json.dumps(progress.frame['deep_workflow']['job']),
            )
            with self.admissions.store.transaction():
                try:
                    self._validate_provider_pin(entry.actor_id, progress.frame)
                except ValueError as error:
                    return self.terminate_goal_proposal(
                        key, activation=activation, now=now,
                        status='stale', reason=str(error),
                    )
                reason = self._deep_attention_reservation_rejection(job, now=now)
                if reason is not None:
                    status = 'cancelled' if reason.endswith('_cancelled') else 'stale'
                    return self.terminate_goal_proposal(
                        key, activation=activation, now=now, status=status, reason=reason,
                    )
                result = self._commit_deep_goal_proposal(
                    entry, progress, now=now, context=context,
                )
            # The graph projection uses a separate SQLite connection.
            self.runtime._finish_session_projections(entry.actor_id)
            self.runtime._install_recovery_state(entry.actor_id)
            return result
        context = GoalProposalContext.model_validate(json.loads(progress.request_json)['context'])
        planned = self.runtime._plan_goal_proposal_event(context, progress.completion['output'])
        before = dict(progress.frame)
        after = dict(progress.frame, stage='goal_proposal', goal_event=planned)
        expected_revision = self.admissions.store.event_count(entry.actor_id)
        event = dict(event_type='goal_state_event', producer_ts=entry.producer_ts, payload=planned)
        terminal_progress = CharacterCognitionProgress(
            child_key=key, actor_id=entry.actor_id, input_digest=entry.input_digest,
            revision=progress.revision + 1, stage='goal_proposal', status='completed',
            frame=after, plan=dict(
                expected_revision=expected_revision, events=[event], before=before, after=after),
            completion=progress.completion, request_json=progress.request_json,
            reason='', progress_digest='')
        terminal_progress = terminal_progress.model_copy(update={
            'progress_digest': _digest(terminal_progress.model_dump(mode='json', exclude={'progress_digest'}))})
        result = self.admissions.store.commit_cognition_goal_proposal(
            actor_id=entry.actor_id, key=key, expected_revision=expected_revision,
            events=[event], before=before, after=after,
            progress=terminal_progress.model_dump(mode='json'),
            expected_progress_revision=progress.revision)
        self.runtime._finish_session_projections(entry.actor_id)
        self.runtime._install_recovery_state(entry.actor_id)
        return result

    def _commit_deep_goal_proposal(self, entry, progress, *, now, context):
        from app.character_agent.models.cognition_proposal import CognitionProposal
        from app.character_agent.models.deep_cognition import DeepCognitionJob, DeepCognitionProposal
        from app.models.character_agent_runtime import CharacterInterpretation

        workflow = progress.frame.get('deep_workflow')
        if not isinstance(workflow, dict):
            raise ValueError('deep_cognition_workflow_missing')
        job = DeepCognitionJob.model_validate_json(json.dumps(workflow.get('job')))
        round_history = workflow.get('round_history')
        if not isinstance(round_history, list) or not round_history:
            raise ValueError('deep_cognition_final_model_evidence_missing')
        final_round = round_history[-1]
        if not isinstance(final_round, dict) or final_round.get('model_role') != 'deep':
            raise ValueError('deep_cognition_final_model_evidence_missing')
        from app.character_agent.models.deep_cognition import DeepModelCallEvidence

        final_model_evidence = DeepModelCallEvidence.model_validate_json(
            json.dumps(final_round.get('model_evidence')),
        )
        if final_model_evidence.role != 'deep':
            raise ValueError('deep_cognition_final_model_evidence_missing')
        proposal = DeepCognitionProposal.model_validate_json(
            json.dumps(progress.completion['deep_proposal']),
        ).validate_for(job)
        interpretation = CharacterInterpretation.model_validate_json(
            proposal.interpretation.model_dump_json(),
        )
        if interpretation.share_info_draft is not None:
            interpretation = interpretation.model_copy(update={
                'share_info_draft': interpretation.share_info_draft.model_copy(
                    update={
                        'producer': 'deep_model',
                        'frozen_evidence_refs': tuple(dict.fromkeys(job.source_refs)),
                        'producer_task_ref': proposal.proposal_id,
                        'model_ref': final_model_evidence.actual_model_ref,
                    },
                ),
            })
            proposal = proposal.model_copy(update={'interpretation': interpretation})
        if interpretation.cognition_status != 'model':
            raise ValueError('deep_cognition_interpretation_not_model_output')
        writeback = self._deep_interpretation_writeback(entry.actor_id, proposal)
        events = self.runtime._plan_cognition_update(
            actor_id=entry.actor_id, producer_ts=entry.producer_ts, interpretation=writeback,
        )
        events.append(self.runtime._plan_interpretation_event(entry.producer_ts, interpretation))
        goal_output = {
            'active_goal_frame': proposal.active_goal_frame.model_dump(mode='json'),
            'evidence_refs': list(proposal.evidence_refs),
        }
        planned_goal = self.runtime._plan_goal_proposal_event(context, goal_output)
        events.append(dict(event_type='goal_state_event', producer_ts=entry.producer_ts, payload=planned_goal))
        cognition_proposal = CognitionProposal(
            proposal_id=proposal.proposal_id, actor_id=proposal.actor_id,
            source_refs=job.source_refs, producer='deep_model', task_class='deep_reasoning',
            model_ref=final_model_evidence.actual_model_ref, base_read_set=job.base_read_set,
            read_set_digest=job.read_set_digest, created_at=job.created_at,
            expires_at=job.expires_at, cancel_generation=job.cancel_generation,
            interpretation=interpretation.model_dump(mode='json'),
        )
        proposal_evidence = {
            'proposal': cognition_proposal.model_dump(mode='json'),
            'deep_proposal': proposal.model_dump(mode='json'),
            'round_history': round_history,
        }
        before = dict(progress.frame)
        after = dict(progress.frame, goal_event=planned_goal,
            deep_cognition_proposal=proposal.model_dump(mode='json'))
        expected_revision = self.admissions.store.event_count(entry.actor_id)
        terminal_progress = CharacterCognitionProgress(
            child_key=entry.child_key, actor_id=entry.actor_id, input_digest=entry.input_digest,
            revision=progress.revision + 1, stage='goal_proposal', status='completed',
            frame=after, plan=dict(expected_revision=expected_revision, events=events,
                before=before, after=after), completion=progress.completion,
            request_json=progress.request_json, reason='', progress_digest='',
        )
        terminal_progress = terminal_progress.model_copy(update={
            'progress_digest': _digest(terminal_progress.model_dump(mode='json', exclude={'progress_digest'})),
        })
        result = self.admissions.store.commit_cognition_goal_proposal(
            actor_id=entry.actor_id, key=entry.child_key, expected_revision=expected_revision,
            events=events, before=before, after=after,
            progress=terminal_progress.model_dump(mode='json'),
            expected_progress_revision=progress.revision,
            proposal_evidence=proposal_evidence,
        )
        self._settle_deep_attention(job, result['progress'], outcome='completed', now=now)
        return result

    def _deep_interpretation_writeback(self, actor_id, proposal):
        store = self.admissions.store
        interpretation = proposal.interpretation
        evidence_refs = tuple(dict.fromkeys((
            *proposal.evidence_refs,
            *(ref for comparison in proposal.hypothesis_comparison
              for ref in (*comparison.supporting_evidence_refs, *comparison.contradicting_evidence_refs)),
            *(ref for assessment in proposal.subjective_assessments for ref in assessment.evidence_refs),
        )))
        evidence_key = self.runtime._cognition_digest([actor_id, 'l2_full', evidence_refs])
        evidence = store.read_receipt(actor_id, kind='cognition_proposal_evidence', key=evidence_key)
        ordinary_key = evidence['proposal_id'] if evidence is not None else None
        ordinary_source_refs = evidence_refs
        if ordinary_key is None and len(evidence_refs) == 1:
            percept = store.read_event(actor_id, event_id=evidence_refs[0])
            if percept is not None and percept['event_type'] == 'character_perceived_event':
                source = percept['payload']['source_candidate_event_id']
                lane = store.read_receipt(actor_id, kind='cognition_turn_lane', key=f'{source}:slow_analysis')
                if lane is not None:
                    ordinary_key = f"{lane['turn_id']}:{lane['stage']}"
                    ordinary_source_refs = (source,)
        if ordinary_key is None:
            return interpretation
        stage = store.read_receipt(actor_id, kind='cognition_stage', key=f'{ordinary_key}/effects')
        if stage is None:
            return interpretation
        ordinary = stage['plan']['after'].get('cognition_proposal')
        if (ordinary is None or ordinary['task_class'] != 'l2_full'
                or tuple(ordinary['source_refs']) != ordinary_source_refs):
            return interpretation

        # Only applied effects claim a field. The full model interpretation is retained in the receipt.
        committed = stage['plan']['events']
        beliefs = {event['payload']['proposition_key'] for event in committed
                   if event['event_type'] == 'knowledge_belief_event'}
        relationships = {event['payload']['entity_id'] for event in committed
                         if event['event_type'] == 'social_cognition_event'}
        higher_order = {(event['payload']['subject_actor_id'], event['payload']['proposition_key'])
                        for event in committed if event['event_type'] == 'higher_order_belief_event'}
        dynamic = interpretation.dynamic_state_delta
        if any(event['event_type'] == 'dynamic_state_event' for event in committed):
            resolved = ordinary['interpretation']['dynamic_state_delta']
            dynamic = type(dynamic).model_validate({
                field: value for field, value in dynamic.as_mapping().items() if resolved.get(field) is None
            })
        return interpretation.model_copy(update={
            'belief_deltas': [delta for delta in interpretation.belief_deltas
                              if delta.proposition_key not in beliefs],
            'social_deltas': [delta for delta in interpretation.social_deltas
                              if delta.entity_id not in relationships],
            'higher_order_deltas': [delta for delta in interpretation.higher_order_deltas
                                    if (delta.subject_actor_id, delta.proposition_key) not in higher_order],
            'dynamic_state_delta': dynamic,
        })

    def terminate_goal_proposal(self, key, *, activation, now, status, reason):
        """Persist a slow proposal terminal rejection without producing goal truth."""
        self.admissions._owner()
        entry = self.admissions.read(key)
        if entry is None:
            raise ValueError('cognition_admission_missing')
        if activation is None:
            if (status != 'stale' or reason != 'cognition_admission_expired'
                    or not math.isfinite(now) or now < entry.expires_at):
                raise ValueError('cognition_activation_invalid')
        elif (activation.actor_id != entry.actor_id
              or not self.runtime.activation_is_current(activation.lock_ref, activation.token)):
            raise ValueError('cognition_activation_invalid')
        if status not in {'stale', 'cancelled', 'failed'} or not isinstance(reason, str) or not reason.strip():
            raise ValueError('cognition_goal_proposal_terminal_invalid')
        with self.admissions.store.transaction():
            progress = self.admissions.read_progress(key)
            if entry.source_kind != 'goal_proposal_trigger' or (progress is not None and progress.stage != 'goal_proposal'):
                raise ValueError('cognition_goal_proposal_progress_required')
            if progress is not None and progress.status in {'completed', 'stale', 'cancelled', 'failed'}:
                terminal = self.admissions.store.read_receipt(entry.actor_id, kind='cognition_goal_terminal', key=key)
                if terminal is None:
                    raise ValueError('cognition_goal_proposal_terminal_missing')
                return {'terminal': terminal, 'progress': progress}
            if progress is None:
                from app.character_agent.gateway.goal_proposal import GoalProposalContext

                context = GoalProposalContext.model_validate(entry.payload['context'])
                frame = self._goal_proposal_frame(entry, context)
                self.admissions._validate_contract_source_pins(frame, entry.source_pins)
                job_payload = entry.payload.get('deep_cognition_job')
                previous_revision = 0
            else:
                frame = progress.frame
                workflow = frame.get('deep_workflow')
                job_payload = workflow['job'] if isinstance(workflow, dict) else None
                previous_revision = progress.revision
            if job_payload is not None:
                from app.character_agent.models.deep_cognition import DeepCognitionJob

                job = DeepCognitionJob.model_validate_json(json.dumps(job_payload))
                self._release_deep_attention(job, reason=status, now=now)
            terminal = CharacterCognitionProgress(child_key=key, actor_id=entry.actor_id,
                input_digest=entry.input_digest, revision=previous_revision + 1,
                stage='goal_proposal', status=status, frame=frame,
                plan=progress.plan if progress else None,
                completion=progress.completion if progress else None,
                request_json=progress.request_json if progress else None,
                reason=reason, progress_digest='')
            terminal = terminal.model_copy(update={
                'progress_digest': _digest(terminal.model_dump(mode='json', exclude={'progress_digest'}))})
            return self.admissions.store.commit_cognition_goal_proposal(
                actor_id=entry.actor_id, key=key, expected_revision=self.admissions.store.event_count(entry.actor_id),
                events=[], before={}, after={}, progress=terminal.model_dump(mode='json'),
                expected_progress_revision=previous_revision)

    def begin_entry(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        previous = self.admissions.read_progress(key)
        if previous is not None:
            return previous
        background = entry.source_kind == 'run_background_cognition_tick'
        planned = self.runtime._plan_background_entry(entry.actor_id, entry.producer_ts) if background else self.runtime._plan_siming_entry(entry.payload)
        if not planned['supported']:
            raise ValueError('cognition_entry_actor_not_supported')
        frame = dict(actor_id=entry.actor_id, stage='entry', source_kind=entry.source_kind,
            producer_ts=entry.producer_ts, source_pins=entry.source_pins,
            social_ticks=self.runtime._cognition_social_ticks(entry.actor_id),
            last_background=self.runtime._last_background_tick_ms.get(entry.actor_id),
            actor_pin=[list(pair) for pair in self.runtime._capture_cognition_pin(entry.actor_id)])
        after = dict(frame, entry_after=planned['after'], normalized_payload=planned['normalized_payload'],
            cadence=dict(deferred=planned['result'] is not None, last_tick=self.runtime._last_cognition_tick_ms.get(entry.actor_id)) if background else self.runtime._plan_cognition_cadence(entry.actor_id, entry.producer_ts,
                wake_up=self.runtime._is_wake_up_input(planned['normalized_payload'])))
        if background and planned['result'] is not None:
            after.update(background_result=planned['result'], commands=[])
        plan = dict(expected_revision=self.admissions.store.event_count(entry.actor_id),
            events=planned['events'], before=frame, after=after)
        plan['self_write_pin'] = self.runtime._cognition_entry_self_write_pin(entry.actor_id, plan) if planned['after'] is not None else {}
        return self.admissions.advance_progress(key=key, expected_revision=0, stage='entry',
            status='commit_started', frame=frame, plan=plan, now=now)

    def resume_entry(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress is None or progress.stage != 'entry':
            raise ValueError('cognition_entry_progress_required')
        if progress.status in {'stage_ready', 'completed'}:
            return progress
        if progress.status != 'commit_started':
            raise ValueError('cognition_entry_progress_invalid')
        plan = progress.plan
        existing = self.admissions.store.read_receipt(entry.actor_id, kind='cognition_stage', key=f'{key}/entry')
        if existing is None:
            self._validate_entry_pin(entry.actor_id, plan, self_write=False)
        self.admissions.store.commit_cognition_stage(actor_id=entry.actor_id,
            key=f'{key}/entry', expected_revision=plan['expected_revision'],
            events=plan['events'], before=plan['before'], after=plan['after'])
        if self.admissions.store.event_count(entry.actor_id) != plan["expected_revision"] + len(plan["events"]):
            raise ValueError("cognition_stage_head_changed")
        if existing is not None:
            # 完整原 receipt/key 已核对，只有精确原计划的自写值可以与 before 不同。
            self._validate_entry_pin(entry.actor_id, plan, self_write=True)
        # 原 session receipt 先提交；投影和局部 after 安装失败仍保留 commit_started 可恢复。
        self.runtime._finish_session_projections(entry.actor_id)
        self.runtime._install_cognition_entry_after(entry.actor_id, plan)
        return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
            stage='entry', status='completed' if plan['after']['cadence']['deferred'] else 'stage_ready', frame=plan['after'], now=now)

    def _validate_entry_pin(self, actor_id, plan, *, self_write):
        before = dict(plan['before']['actor_pin'])
        current = dict(self.runtime._capture_cognition_pin(actor_id, policy_id=plan['before'].get('policy_id', '')))
        allowed = plan['self_write_pin'] if self_write else {}
        if set(before) != set(current) or any(value != before[field] and value != allowed.get(field)
                for field, value in current.items()):
            raise ValueError('cognition_entry_stale_pin')

    def prepare_l2(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'l2' and progress.status == 'provider_pending':
            self.validate_l2_attention_pending(progress, now=now)
            self._validate_provider_pin(entry.actor_id, progress.frame)
            self.runtime._finish_session_projections(entry.actor_id)
            return progress
        if progress.stage != 'entry' or progress.status != 'stage_ready':
            raise ValueError('cognition_l2_entry_not_ready')
        self._validate_entry_pin(entry.actor_id, progress.plan, self_write=True)
        request, context = self.runtime._freeze_siming_l2_request(
            entry.actor_id, dict(progress.frame, source_event_ref=key))
        revision = self.admissions.store.event_count(entry.actor_id)
        pins = dict(self.runtime._capture_cognition_pin(entry.actor_id))
        self.runtime._validate_learning_contract(entry.actor_id, context, actor_pins=pins)
        pins['timeline'] = self.runtime._cognition_digest(revision + 1)
        frame = dict(progress.frame, stage='l2', actor_pin=[list(pair) for pair in sorted(pins.items())],
            l2_profile=self.runtime._l2._profile_cache[entry.actor_id])
        if 'capability_envelope' in context:
            frame.update(turn_id=context['turn_context']['turn_id'],
                capability_envelope=context['capability_envelope'], cognition_policy=context['cognition_policy'],
                envelope_digest=context['capability_envelope']['envelope_digest'],
                policy_digest=context['cognition_policy']['policy_digest'])
        text = request.decode('utf-8')
        with self.admissions.store.transaction():
            if self.ordinary_attention_profile_revision is not None:
                policy = self.attention_owner.resource_policy
                if policy is None:
                    raise ValueError('attention_resource_values_unknown')
                reservation = self.attention_owner.admit(
                    actor_id=entry.actor_id, job_id=f'{key}/l2', source_ref=key, task_class='l2_full',
                    profile_revision=self.ordinary_attention_profile_revision,
                    policy_revision=policy.policy_revision, priority='normal', effort='full',
                    now=now, expires_at=entry.expires_at,
                )
                frame['l2_attention_reservation_ref'] = reservation['receipt_id']
            frame = freeze_fields(self.admissions.store, frame, actor_id=entry.actor_id,
                child_key=key, origin_stage='l2', fields={'context': context})
            self.admissions.store.commit_cognition_stage(actor_id=entry.actor_id, key=f'{key}/l2/request',
                expected_revision=revision, events=[dict(event_type='l2_reasoning_request', producer_ts=entry.producer_ts,
                    payload=json.loads(text))], before=progress.frame, after=frame)
            result = self.admissions.advance_progress(key=key, expected_revision=progress.revision,
                stage='l2', status='provider_pending', frame=frame, request_json=text, now=now)
        self.runtime._finish_session_projections(entry.actor_id)
        return result

    def _validate_provider_pin(self, actor_id, frame):
        if dict(self.runtime._capture_cognition_pin(actor_id, policy_id=frame.get('policy_id', ''))) != dict(frame['actor_pin']):
            raise ValueError('cognition_provider_stale_pin')

    @staticmethod
    def _typed_proposal_key(key, task_kind, request):
        subject = request.target_field if isinstance(request, ScoreRequest) else 'noul'
        return f'{key}/typed/{task_kind}/{subject}'

    def _validate_typed_proposal_source(self, entry, request, *, now):
        if request.actor_id != entry.actor_id or request.source_refs != (entry.source_event['event_id'],):
            raise ValueError('cognition_typed_proposal_source_mismatch')
        if not entry.admitted_at <= request.created_at <= now < request.expires_at <= entry.expires_at:
            raise ValueError('cognition_typed_proposal_expired')

    def _validate_typed_proposal_parent(self, entry, request, *, preparing):
        progress = self.admissions.read_progress(entry.child_key)
        if (progress is None or progress.stage != 'l2'
                or progress.status not in {'provider_pending', 'result_ready'}):
            raise ValueError('cognition_typed_proposal_not_pending')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        if request.read_set != dict(progress.frame['actor_pin']):
            raise ValueError('cognition_provider_stale_pin')
        if preparing and isinstance(request, ScoreRequest):
            prior = self.runtime.get_committed_affect(entry.actor_id).get(request.target_field)
            if prior is None or prior != request.prior_value:
                raise ValueError('cognition_typed_proposal_prior_mismatch')

    def prepare_typed_proposal(self, key, *, activation, now, task_kind, request):
        """Persist a host-authored typed request before calling its provider."""
        if task_kind not in TYPED_LAYA_REQUESTS:
            raise ValueError('cognition_typed_task_unsupported')
        request = TYPED_LAYA_REQUESTS[task_kind].model_validate(request)
        store = self.admissions.store
        with store.transaction():
            entry = self._entry(key, activation, now)
            self._validate_typed_proposal_source(entry, request, now=now)
            self._validate_typed_proposal_parent(entry, request, preparing=True)
            gateway = self.runtime._l2._gateway
            prepared = gateway.prepare_run_request(task_kind=task_kind,
                context=request.model_dump(mode='json'), route_override='laya')
            request_json = gateway.freeze_prepared_request(prepared).decode('utf-8')
            receipt_key = self._typed_proposal_key(key, task_kind, request)
            store.commit_cognition_stage(actor_id=entry.actor_id, key=f'{receipt_key}/request',
                expected_revision=store.event_count(entry.actor_id), events=[],
                before={}, after={'request_json': request_json})
        return request_json

    def record_typed_proposal(self, key, *, activation, now, proposal):
        """Record diagnostic model evidence in the original stage receipt without a domain update."""
        from app.character_agent.gateway.laya_provider import LayaSystemOneProvider

        task_kind = proposal.get('task_kind')
        if task_kind not in TYPED_LAYA_PROPOSALS:
            raise ValueError('cognition_typed_task_unsupported')
        validated = TYPED_LAYA_PROPOSALS[task_kind].model_validate(proposal)
        if validated.provider_revision != LayaSystemOneProvider.PROVIDER_REVISION:
            raise ValueError('cognition_typed_proposal_provider_mismatch')
        store = self.admissions.store
        with store.transaction():
            entry = self._entry(key, activation, now)
            request = validated.request
            self._validate_typed_proposal_source(entry, request, now=now)
            receipt_key = self._typed_proposal_key(key, task_kind, request)
            frozen = store.read_receipt(entry.actor_id, kind='cognition_stage', key=f'{receipt_key}/request')
            context = request.model_dump(mode='json')
            if frozen is None or json.loads(frozen['plan']['after']['request_json'])['context'] != context:
                raise ValueError('cognition_typed_proposal_request_mismatch')
            result_key = f'{receipt_key}/effects'
            after = {'typed_proposal': validated.model_dump(mode='json')}
            existing = store.read_receipt(entry.actor_id, kind='cognition_stage', key=result_key)
            if existing is not None:
                if existing['plan']['after'] != after:
                    raise ValueError('cognition_stage_conflict')
                return existing
            self._validate_typed_proposal_parent(entry, request, preparing=False)
            return store.commit_cognition_stage(actor_id=entry.actor_id, key=result_key,
                expected_revision=store.event_count(entry.actor_id), events=[],
                before={'request_json': frozen['plan']['after']['request_json']}, after=after)

    def revalidate_suggestion_acceptance(self, *, decision, packet, now_monotonic):
        from app.character_agent.models.private_world_snapshot import CharacterPrivateWorldSnapshot
        from app.character_agent.models.turn_context import CharacterTurnContext
        from app.models.character_agent_runtime import (
            CharacterInterpretation,
            CharacterIntentDecision,
            CharacterSuggestionDecision,
            CharacterSuggestionPacket,
        )

        decision = CharacterSuggestionDecision.model_validate(decision)
        packet = CharacterSuggestionPacket.model_validate(packet)
        if (decision.decision != 'accepted' or decision.actor_id != packet.actor_id
                or decision.suggestion_ref != packet.suggestion_ref
                or decision.candidate_id != packet.candidate_id):
            raise ValueError('suggestion_revalidation_identity_mismatch')
        key = packet.source_cognition_task_ref
        if not key:
            return {'valid': False, 'reason': 'suggestion_cognition_source_missing'}
        progress = self.admissions.read_progress(key)
        if (progress is None or progress.actor_id != packet.actor_id
                or progress.stage != 'suggestion' or progress.status != 'completed'):
            return {'valid': False, 'reason': 'suggestion_cognition_progress_unavailable'}
        persisted_packet = progress.frame.get('suggestion')
        if not isinstance(persisted_packet, dict) or CharacterSuggestionPacket.model_validate(
                persisted_packet) != packet:
            return {'valid': False, 'reason': 'suggestion_cognition_packet_mismatch'}
        packet_event = self.admissions.store.read_committed_event_for_receipt(
            packet.actor_id,
            kind='character_suggestion_pending',
            key=packet.suggestion_ref,
        )
        if (packet_event is None or packet_event.get('event_type') != 'character_agent_suggestion_packet'
                or CharacterSuggestionPacket.model_validate(packet_event.get('payload')) != packet):
            return {'valid': False, 'reason': 'suggestion_cognition_source_missing'}
        if not isinstance(progress.completion, dict) or not isinstance(progress.completion.get('output'), dict):
            return {'valid': False, 'reason': 'suggestion_l3_output_missing'}

        prepared = self.runtime._cognition_frame_value(progress.frame, 'l3_prepared')
        if not isinstance(prepared, dict):
            return {'valid': False, 'reason': 'suggestion_l3_prepared_missing'}
        from app.character_agent.planning.l3_planner import PreparedCharacterIntentPlan

        original_prepared = PreparedCharacterIntentPlan.from_json_value(prepared)
        try:
            original_plan = self.runtime._l3.plan_intent_completion(
                original_prepared, progress.completion['output'],
            )
            original_decision = self.runtime._l3.decision_from_plan(
                original_plan, interpretation=original_prepared.interpretation,
            )
        except ValueError as error:
            return {'valid': False, 'reason': str(error)}
        if (original_prepared.candidate_digest != packet.candidate_digest
                or original_decision.candidate_id != packet.candidate_id
                or original_decision.candidate_digest != packet.candidate_digest
                or original_decision.candidate_revision_pins != packet.candidate_revision_pins):
            return {'valid': False, 'reason': 'suggestion_l3_candidate_mismatch'}

        expected_actor_pin = dict(progress.frame.get('actor_pin', []))
        current_actor_pin = dict(self.runtime._capture_cognition_pin(
            packet.actor_id, policy_id=str(progress.frame.get('policy_id', '') or ''),
        ))
        if current_actor_pin != expected_actor_pin:
            return {'valid': False, 'reason': 'suggestion_revision_stale'}

        current_prepared, _ = self.runtime._freeze_suggestion_request(packet.actor_id, progress.frame)
        try:
            current_plan = self.runtime._l3.plan_intent_completion(
                current_prepared, progress.completion['output'],
            )
            current_decision = self.runtime._l3.decision_from_plan(
                current_plan, interpretation=current_prepared.interpretation,
            )
        except ValueError as error:
            return {'valid': False, 'reason': str(error)}
        if (current_prepared.candidate_digest != packet.candidate_digest
                or current_decision.candidate_id != packet.candidate_id
                or current_decision.candidate_digest != packet.candidate_digest
                or current_decision.candidate_revision_pins != packet.candidate_revision_pins):
            return {'valid': False, 'reason': 'suggestion_l3_candidate_stale'}

        frozen_context = self.runtime._cognition_frame_value(progress.frame, 'context')
        raw_turn_context = frozen_context.get('turn_context') if isinstance(frozen_context, dict) else None
        turn_context = (
            CharacterTurnContext.model_validate(raw_turn_context)
            if isinstance(raw_turn_context, dict)
            else self.runtime._durable_cognition_turn_context(progress.frame)
        )
        snapshot = CharacterPrivateWorldSnapshot.model_validate(current_prepared.snapshot)
        execution_plan = self.runtime._build_execution_plan(
            packet.actor_id,
            snapshot,
            CharacterInterpretation.model_validate(progress.frame['interpretation']),
            current_decision,
            causation_id=turn_context.causation_id,
            correlation_id=turn_context.correlation_id,
            producer_ts=packet.producer_ts,
            turn_context=turn_context,
        )
        if execution_plan.get('execution_status') in {
            'admission_rejected', 'stale_commitment_revision', 'recovery_required',
        }:
            return {'valid': False, 'reason': str(execution_plan['execution_status'])}
        try:
            contract = self.runtime._l4_executor.build_execution_contract(
                snapshot=snapshot,
                interpretation=CharacterInterpretation.model_validate(progress.frame['interpretation']),
                decision=current_decision,
                turn_context=turn_context,
                now_monotonic=now_monotonic,
                speech_lease=self.runtime._speech_lease_for_turn(packet.actor_id, current_decision, turn_context),
            )
        except ValueError as error:
            return {'valid': False, 'reason': str(error)}
        realization_metadata = self.runtime._l4.realization_metadata_from_execution_plan(execution_plan)
        contract_payload = contract.model_dump(mode='json')
        allowed_hints = dict(contract_payload['allowed_realization_hints'])
        allowed_hints['skill'] = realization_metadata
        from app.character_agent.models.character_execution import CharacterExecutionContract

        contract = CharacterExecutionContract.model_validate({
            **contract_payload,
            'allowed_realization_hints': allowed_hints,
        })
        if dict(self.runtime._capture_cognition_pin(
                packet.actor_id, policy_id=str(progress.frame.get('policy_id', '') or ''),
        )) != expected_actor_pin:
            return {'valid': False, 'reason': 'suggestion_revision_stale'}
        return {
            'valid': True,
            'l3_revalidated': True,
            'l4_revalidated': True,
            'candidate_id': current_decision.candidate_id,
            'candidate_digest': current_decision.candidate_digest,
            'candidate_revision_pins': dict(current_decision.candidate_revision_pins),
            'execution_contract_digest': 'sha256:' + self.runtime._cognition_digest(contract),
        }

    def cancel(self, key, *, activation, now, reason):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress is None or progress.status in {'completed', 'stale', 'cancelled', 'failed'}:
            if progress is not None and progress.status == 'cancelled' and progress.reason == reason:
                return progress
            raise ValueError('cognition_progress_terminal')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('cognition_cancel_reason_required')
        if progress.stage == 'goal_proposal':
            self.terminate_goal_proposal(key, activation=activation, now=now,
                status='cancelled', reason=reason)
            return self.admissions.read_progress(key)
        if progress.status not in {'provider_pending', 'result_ready', 'commit_started'}:
            raise ValueError('cognition_progress_not_cancellable')
        with self.admissions.store.transaction():
            if progress.status == 'commit_started':
                if progress.stage == 'entry':
                    raise ValueError('cognition_stage_already_committed')
                committed = self.admissions.store.read_receipt(
                    entry.actor_id, kind='cognition_stage', key=f'{key}/{progress.stage}/effects')
                if committed is not None:
                    raise ValueError('cognition_stage_already_committed')
            self.release_l2_attention(progress, reason='cancelled', now=now)
            return self.admissions.advance_progress(
                key=key, expected_revision=progress.revision, stage=progress.stage,
                status='cancelled', frame=progress.frame, plan=progress.plan,
                completion=progress.completion, request_json=progress.request_json,
                reason=reason, now=now)

    def accept_l2(self, key, *, activation, now, output, model_ref=None):
        if model_ref is not None and (not isinstance(model_ref, str) or not model_ref.strip()):
            raise ValueError('cognition_provider_model_ref_invalid')
        return self._accept_provider(key, activation=activation, now=now, output=output,
            stage='l2', model_ref=model_ref)

    def accept_l3(self, key, *, activation, now, output):
        return self._accept_provider(key, activation=activation, now=now, output=output, stage='l3')

    def accept_suggestion(self, key, *, activation, now, output):
        return self._accept_provider(key, activation=activation, now=now, output=output, stage='suggestion')

    def accept_provider_error(self, key, *, activation, now, stage, error):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if stage not in {'l2', 'l3'} or not isinstance(error, Exception):
            raise ValueError('cognition_provider_error_invalid')
        failure = dict(type=type(error).__name__, message=str(error))
        if progress.stage == stage and progress.status == 'result_ready':
            if progress.completion.get('error') != failure:
                raise ValueError('cognition_progress_completion_conflict')
            return progress
        if progress.stage != stage or progress.status != 'provider_pending':
            raise ValueError(f'cognition_{stage}_provider_not_pending')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        # 原异常仍在 owner 边界时冻结原 fallback；重开不重建异常类或再次规划。
        fallback = self.runtime._plan_provider_failure(progress.frame, stage, error)
        with self.admissions.store.transaction():
            self.release_l2_attention(progress, reason='failed', now=now)
            return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
                stage=stage, status='result_ready', frame=progress.frame,
                completion=dict(error=failure, fallback=fallback), now=now)

    def _accept_provider(self, key, *, activation, now, output, stage, model_ref=None):
        completion = dict(output=output)
        if stage == 'l2' and model_ref is not None:
            completion['model_ref'] = model_ref.strip()
        replayable_statuses = {'result_ready'}
        if stage == 'l2':
            replayable_statuses.update({'commit_started', 'stage_ready', 'completed'})
        with self.admissions.store.transaction():
            entry = self._entry(key, activation, now)
            progress = self.admissions.read_progress(key)
            if progress is not None and progress.stage == stage and progress.status in replayable_statuses:
                if progress.completion != completion:
                    raise ValueError('cognition_progress_completion_conflict')
                return progress
            if progress is None or progress.stage != stage or progress.status != 'provider_pending':
                raise ValueError(f'cognition_{stage}_provider_not_pending')
            self._validate_provider_pin(entry.actor_id, progress.frame)
            self.validate_l2_attention_pending(progress, now=now)
            return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
                stage=stage, status='result_ready', frame=progress.frame, completion=completion, now=now)

    def freeze_l2(self, key, *, activation, now, score_calibrations=()):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'l2' and progress.status == 'commit_started':
            return progress
        if progress.status in {'cancelled', 'stale', 'failed'}:
            raise ValueError('cognition_progress_terminal')
        if progress.stage != 'l2' or progress.status != 'result_ready':
            raise ValueError('cognition_l2_result_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        output = progress.completion.get('output')
        replacements = {}
        if isinstance(output, dict):
            output = dict(output)
            draft = output.get('share_info_draft')
            if isinstance(draft, dict):
                output['share_info_draft'] = dict(
                    draft,
                    producer_task_ref=f'{key}/l2',
                    model_ref=progress.completion.get('model_ref'),
                )
            for item in score_calibrations:
                calibration = ScoreCalibration.model_validate(item)
                field = calibration.target_field
                if field in replacements:
                    raise ValueError('cognition_typed_proposal_calibration_conflict')
                receipt_ref = f'{key}/typed/score/{field}/effects'
                receipt = self.admissions.store.read_receipt(entry.actor_id, kind='cognition_stage', key=receipt_ref)
                if receipt is None:
                    continue
                score = ScoreProposal.model_validate(receipt['plan']['after']['typed_proposal'])
                if (score.request.read_set != dict(progress.frame['actor_pin'])
                        or score.request.target_field != field or score.provider_revision != calibration.provider_revision
                        or now >= score.request.expires_at):
                    continue
                replacements[field] = dict(receipt_ref=receipt_ref, calibration_revision=calibration.revision,
                    expires_at=score.request.expires_at, value=calibration.project(score.score))
            if replacements:
                dynamic_delta = output.get('dynamic_state_delta')
                output['dynamic_state_delta'] = {
                    **(dynamic_delta if isinstance(dynamic_delta, dict) else {}),
                    **{field: record['value'] for field, record in replacements.items()},
                }
        events, interpretation = self.runtime._plan_l2_effects(progress.frame, output,
            fallback=progress.completion.get('fallback'))
        noul_ref = f'{key}/typed/noul/noul/effects'
        noul_receipt = self.admissions.store.read_receipt(
            entry.actor_id, kind='cognition_stage', key=noul_ref)
        if noul_receipt is not None:
            from app.character_agent.models.typed_cognition import NoulProposal

            noul = NoulProposal.model_validate(noul_receipt['plan']['after']['typed_proposal'])
            proposition_key = 'noul:' + self.runtime._cognition_digest([
                entry.actor_id, noul.request.proposition, noul.request.polarity,
                list(noul.request.source_refs),
            ])
            events.append({
                'event_type': 'knowledge_belief_event',
                'producer_ts': int(now),
                'payload': {
                    'proposition_key': proposition_key,
                    'proposition': noul.request.proposition,
                    'state': 'suspected',
                    'confidence': None,
                    'probability_true': noul.probability_true,
                    'polarity': noul.request.polarity,
                    'calibration_status': 'uncalibrated',
                    'source_refs': list(noul.request.source_refs),
                    'typed_proposal_receipt_ref': noul_ref,
                },
            })
        read_set = dict(progress.frame['actor_pin'])
        source_refs = [entry.source_event['event_id']]
        for ref in entry.payload.get('evidence_refs', []):
            if isinstance(ref, str) and ref and ref not in source_refs:
                source_refs.append(ref)
        proposal = CognitionProposal(
            proposal_id=f'{key}/l2', actor_id=entry.actor_id,
            source_refs=tuple(source_refs), producer='l2_reasoner', task_class='l2_full',
            model_ref=progress.completion.get('model_ref'), base_read_set=read_set,
            read_set_digest=self.runtime._cognition_digest(read_set), created_at=now,
            expires_at=entry.expires_at, cancel_generation=0,
            interpretation=interpretation)
        revision = self.admissions.store.event_count(entry.actor_id)
        pins = dict(progress.frame['actor_pin'])
        own = dict(timeline=self.runtime._cognition_digest(revision + len(events)))
        for event in events:
            if event['event_type'] == 'dynamic_state_event':
                own['dynamic'] = self.runtime._cognition_digest(event['payload'])
        pins.update(own)
        after = dict(progress.frame, interpretation=interpretation,
            cognition_proposal=proposal.model_dump(mode='json'),
            actor_pin=[list(pair) for pair in sorted(pins.items())])
        if replacements:
            after['typed_score_replacements'] = replacements
        plan = dict(expected_revision=revision, before=progress.frame, after=after, events=events, self_write_pin=own)
        with self.admissions.store.transaction():
            self._validate_provider_pin(entry.actor_id, progress.frame)
            return self.admissions.advance_progress(key=key, expected_revision=progress.revision, stage='l2',
                status='commit_started', frame=progress.frame, plan=plan, now=now)

    def resume_l2(self, key, *, activation, now):
        return self._resume_effects(key, activation=activation, now=now, stage='l2')

    def resume_l3(self, key, *, activation, now):
        return self._resume_effects(key, activation=activation, now=now, stage='l3')

    def resume_suggestion(self, key, *, activation, now):
        return self._resume_effects(key, activation=activation, now=now, stage='suggestion')

    def _resume_effects(self, key, *, activation, now, stage):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == stage and progress.status in {'stage_ready', 'completed'}:
            return progress
        if progress.stage != stage or progress.status != 'commit_started':
            raise ValueError(f'cognition_{stage}_commit_not_started')
        plan = progress.plan
        with self.admissions.store.transaction():
            current = self.admissions.read_progress(key)
            if current != progress:
                raise ValueError('cognition_progress_conflict')
            existing = self.admissions.store.read_receipt(entry.actor_id, kind='cognition_stage', key=f'{key}/{stage}/effects')
            proposal = plan['after'].get('cognition_proposal') if stage == 'l2' else None
            evidence_key = None
            evidence_receipt = None
            if proposal is not None:
                evidence_key = self.runtime._cognition_digest([
                    entry.actor_id, proposal['task_class'], proposal['source_refs']])
                evidence_receipt = self.admissions.store.read_receipt(
                    entry.actor_id, kind='cognition_proposal_evidence', key=evidence_key)
                if evidence_receipt is not None and evidence_receipt['proposal_id'] != proposal['proposal_id']:
                    raise ValueError('cognition_proposal_duplicate_evidence')
            if existing is None:
                self._validate_entry_pin(entry.actor_id, plan, self_write=False)
                if stage == 'l2' and any(now >= replacement['expires_at']
                        for replacement in plan['after'].get('typed_score_replacements', {}).values()):
                    raise ValueError('cognition_typed_proposal_expired')
            reservation = (
                self.validate_l2_attention_pending(progress, now=now)
                if stage == 'l2' and existing is None and 'output' in progress.completion else None
            )
            self.admissions.store.commit_cognition_stage(actor_id=entry.actor_id, key=f'{key}/{stage}/effects',
                expected_revision=plan['expected_revision'], events=plan['events'], before=plan['before'], after=plan['after'])
            if reservation is not None:
                self.attention_owner.settle(
                    actor_id=entry.actor_id, job_id=reservation['job_id'],
                    expected_revision=reservation['revision'], outcome='completed',
                    work_receipt_ref=f'{key}/l2/effects', now=now,
                )
            if proposal is not None and evidence_receipt is None:
                self.admissions.store.save_receipt(entry.actor_id, kind='cognition_proposal_evidence',
                    key=evidence_key, receipt=dict(proposal_id=proposal['proposal_id'],
                        source_refs=proposal['source_refs'], task_class=proposal['task_class']))
            if stage == 'execution' and existing is None and not plan['after']['execution']['deferred']:
                self.admissions.store.save_runtime_state(entry.actor_id,
                    expected_head=plan['expected_revision']+len(plan['events']),
                    snapshot={'continuity_state': plan['after']['execution']['continuity']})
        if self.admissions.store.event_count(entry.actor_id) != plan['expected_revision'] + len(plan['events']):
            raise ValueError('cognition_stage_head_changed')
        if existing is not None:
            self._validate_entry_pin(entry.actor_id, plan, self_write=True)
        self.runtime._finish_session_projections(entry.actor_id)
        self.runtime._install_recovery_state(entry.actor_id)
        if stage == 'execution':
            self.runtime._install_execution_request_state(entry.actor_id, plan['after']['execution'])
            if not plan['after']['execution']['deferred']:
                self.runtime._persist_graph_continuity(actor_id=entry.actor_id, producer_ts=entry.producer_ts)
        if stage == 'l3':
            self.runtime._record_shadow_skill_affordance_summary(actor_id=entry.actor_id, producer_ts=entry.producer_ts)
        return self.admissions.advance_progress(key=key, expected_revision=progress.revision, stage=stage,
            status='completed' if stage in {'suggestion', 'execution'} or plan['after'].get('background_result') else 'stage_ready', frame=plan['after'], now=now)

    def prepare_l3(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'l3' and progress.status == 'provider_pending':
            self._validate_provider_pin(entry.actor_id, progress.frame)
            return progress
        if progress.stage != 'l2' or progress.status != 'stage_ready':
            raise ValueError('cognition_l3_l2_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        prepared = self.runtime._freeze_siming_l3_request(entry.actor_id, progress.frame)
        policy_id = str(prepared.behavior_policy.get('candidate_id', '') or '')
        frame = dict(progress.frame, stage='l3',
            policy_id=policy_id,
            actor_pin=[list(pair) for pair in self.runtime._capture_cognition_pin(entry.actor_id, policy_id=policy_id)])
        with self.admissions.store.transaction():
            frame = freeze_fields(self.admissions.store, frame, actor_id=entry.actor_id,
                child_key=key, origin_stage='l3', fields={'l3_prepared': prepared.to_json_value()})
            return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
                stage='l3', status='provider_pending', frame=frame,
                request_json=prepared.request_json.decode('utf-8'), now=now)

    def freeze_l3(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'l3' and progress.status == 'commit_started':
            return progress
        if progress.stage != 'l3' or progress.status != 'result_ready':
            raise ValueError('cognition_l3_result_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        events, decision, own = self.runtime._plan_l3_effects(progress.frame, progress.completion.get('output'),
            fallback=progress.completion.get('fallback'))
        background_result = None
        if entry.source_kind == 'run_background_cognition_tick':
            event, background_result, agenda = self.runtime._plan_background_completion(progress.frame, decision)
            events.append(event)
            own.update(agenda=self.runtime._cognition_digest(agenda), last_background=self.runtime._cognition_digest(entry.producer_ts))
        revision = self.admissions.store.event_count(entry.actor_id)
        own['timeline'] = self.runtime._cognition_digest(revision + len(events))
        pins = dict(progress.frame['actor_pin'])
        pins.update(own)
        consumed = 'error' not in progress.completion
        after = dict(progress.frame, decision=decision, policy_consumed=consumed,
            consumed_policy_ids=sorted(set(progress.frame.get('consumed_policy_ids', [])) | ({progress.frame['policy_id']} if consumed and progress.frame.get('policy_id') else set())),
            actor_pin=[list(pair) for pair in sorted(pins.items())])
        if background_result is not None:
            after.update(background_result=background_result, commands=[], last_background=entry.producer_ts)
        plan = dict(expected_revision=revision, before=progress.frame, after=after, events=events, self_write_pin=own)
        return self.admissions.advance_progress(key=key, expected_revision=progress.revision, stage='l3',
            status='commit_started', frame=progress.frame, plan=plan, now=now)

    def prepare_suggestion(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'suggestion' and progress.status == 'provider_pending':
            self._validate_provider_pin(entry.actor_id, progress.frame)
            return progress
        if progress.stage != 'l3' or progress.status != 'stage_ready':
            raise ValueError('cognition_suggestion_l3_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        if self.runtime.get_control_mode(entry.actor_id) != 'player_priority_assisted':
            raise ValueError('cognition_suggestion_control_mode_invalid')
        if progress.frame['decision']['planning_status'] == 'continuity_floor':
            from app.models.character_agent_runtime import CharacterInterpretation, CharacterIntentDecision
            packet = self.runtime._build_continuity_floor_suggestion(actor_id=entry.actor_id,
                producer_ts=entry.producer_ts,
                interpretation=CharacterInterpretation.model_validate(progress.frame['interpretation']),
                decision=CharacterIntentDecision.model_validate(progress.frame['decision'])).model_dump(mode='json', exclude_none=True)
            packet['source_cognition_task_ref'] = key
            frame = dict(progress.frame, stage='suggestion')
            revision = self.admissions.store.event_count(entry.actor_id)
            own = dict(timeline=self.runtime._cognition_digest(revision+1))
            pins = dict(frame['actor_pin'])
            pins.update(own)
            after = dict(frame, suggestion=packet, commands=[], actor_pin=[list(pair) for pair in sorted(pins.items())])
            plan = dict(expected_revision=revision, before=frame, after=after, self_write_pin=own,
                events=[dict(event_type='character_agent_suggestion_packet', producer_ts=entry.producer_ts, payload=packet)])
            return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
                stage='suggestion', status='commit_started', frame=frame, plan=plan, now=now)
        prepared, context = self.runtime._freeze_suggestion_request(entry.actor_id, progress.frame)
        policy_id = str(prepared.behavior_policy.get('candidate_id', '') or '')
        frame = dict(progress.frame, stage='suggestion', policy_id=policy_id, policy_consumed=False,
            actor_pin=[list(pair) for pair in self.runtime._capture_cognition_pin(entry.actor_id, policy_id=policy_id)])
        with self.admissions.store.transaction():
            frame = freeze_fields(self.admissions.store, frame, actor_id=entry.actor_id,
                child_key=key, origin_stage='suggestion', fields={
                    'l3_prepared': prepared.to_json_value(), 'suggestion_context': context})
            return self.admissions.advance_progress(key=key, expected_revision=progress.revision,
                stage='suggestion', status='provider_pending', frame=frame,
                request_json=prepared.request_json.decode('utf-8'), now=now)

    def freeze_suggestion(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'suggestion' and progress.status == 'commit_started':
            return progress
        if progress.stage != 'suggestion' or progress.status != 'result_ready':
            raise ValueError('cognition_suggestion_result_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        packet = self.runtime._plan_suggestion_effects(progress.frame, progress.completion['output'])
        packet['source_cognition_task_ref'] = key
        revision = self.admissions.store.event_count(entry.actor_id)
        own = dict(timeline=self.runtime._cognition_digest(revision+1),
            policy_consumed=self.runtime._cognition_digest(bool(progress.frame.get('policy_id'))))
        pins = dict(progress.frame['actor_pin'])
        pins.update(own)
        after = dict(progress.frame, suggestion=packet, commands=[], policy_consumed=True,
            consumed_policy_ids=sorted(set(progress.frame.get('consumed_policy_ids', [])) | ({progress.frame['policy_id']} if progress.frame.get('policy_id') else set())),
            actor_pin=[list(pair) for pair in sorted(pins.items())])
        plan = dict(expected_revision=revision, before=progress.frame, after=after, self_write_pin=own,
            events=[dict(event_type='character_agent_suggestion_packet', producer_ts=entry.producer_ts, payload=packet)])
        return self.admissions.advance_progress(key=key, expected_revision=progress.revision, stage='suggestion',
            status='commit_started', frame=progress.frame, plan=plan, now=now)

    def freeze_execution(self, key, *, activation, now):
        entry = self._entry(key, activation, now)
        progress = self.admissions.read_progress(key)
        if progress.stage == 'execution' and progress.status == 'commit_started':
            return progress
        if progress.stage != 'l3' or progress.status != 'stage_ready':
            raise ValueError('cognition_execution_l3_not_ready')
        self._validate_provider_pin(entry.actor_id, progress.frame)
        if self.runtime.get_control_mode(entry.actor_id) == 'player_priority_assisted':
            raise ValueError('cognition_execution_control_mode_invalid')
        effects = self.runtime._plan_execution_effects(progress.frame)
        revision = self.admissions.store.event_count(entry.actor_id)
        own = dict(timeline=self.runtime._cognition_digest(revision+len(effects['events'])),
            continuity=self.runtime._cognition_digest(effects['continuity']),
            social_ticks=self.runtime._cognition_digest(effects['social_ticks']))
        pins = dict(progress.frame['actor_pin'])
        pins.update(own)
        after = dict(progress.frame, stage='execution', execution=effects, commands=effects['commands'],
            social_ticks=effects['social_ticks'],
            actor_pin=[list(pair) for pair in sorted(pins.items())])
        plan = dict(expected_revision=revision, before=progress.frame, after=after,
            events=effects['events'], self_write_pin=own)
        return self.admissions.advance_progress(key=key, expected_revision=progress.revision, stage='execution',
            status='commit_started', frame=dict(progress.frame, stage='execution'), plan=plan, now=now)

    def resume_execution(self, key, *, activation, now):
        return self._resume_effects(key, activation=activation, now=now, stage='execution')
