# UE Shared Production Contract v1

Status: frozen for line 1 backend implementation on 2026-12-02. The line 2 design draft supplied the shared semantics. This file records the production wire names and admission owners implemented in this branch.

## Ownership and trust

```mermaid
flowchart LR
  UE[UE scene bridge] -->|session credential and actor-scoped messages| AUTH[WebSocket session auth]
  AUTH -->|verified actor refs and connection epoch| HOST[Existing CharacterAgentRuntime host owner]
  HOST --> READER[Existing capability reader]
  HOST --> STORE[Existing CharacterAgentSessionStore]
  STORE --> PERCEPT[Private percept admission]
  STORE --> RECEIPT[Feedback and playback receipts]
```

UE binds through the existing `websocket_session_bind`. A deployment-issued credential determines `allowed_actor_refs`. UE cannot provide or enlarge that set. Capability snapshots use `character_agent_action_capability_snapshot`; the authenticated actor scope is checked before the projection is published to the existing runtime reader owner. Projection actor identity, runtime identity, revision, expiry, capability tick, cancellation generation, Pawn binding revision, connection epoch, and source clock domain remain explicit. The host additionally pins the backend-issued session reference and lease expiry. The reader stops returning the snapshot at session lease expiry, and disconnect/revoke clears only snapshots from that session. UE projection expiry remains in the UE clock domain because no approved clock conversion exists. The snapshot is process-local and must be refreshed after reconnect or host restart.

## Message sequence

```mermaid
sequenceDiagram
  participant UE
  participant AUTH as WebSocket session auth
  participant HOST as CharacterAgentRuntime
  participant STORE as CharacterAgentSessionStore
  UE->>AUTH: websocket_session_bind(credential)
  AUTH-->>UE: bound actor scope and connection epoch
  UE->>HOST: capability snapshot
  HOST-->>UE: accepted or explicit rejection
  UE->>HOST: observer raw_fact_event / execution feedback
  HOST->>STORE: actor-scoped admission receipt
  STORE-->>HOST: committed or exact replay
  UE->>HOST: speech playback receipt per receiver
  HOST->>STORE: ordered playback receipt
```

## Shared fields

Capability message type is `character_agent_action_capability_snapshot`, version `ue-action-capability.v1`. Payload fields are `actor_ref`, `binding_revision`, `clock_domain`, `capability_tick`, `cancellation_generation`, and the existing `ActionCapabilityProjection` as `projection`. The host derives `connection_epoch` from the verified binding. `expires_at` remains in the projection's clock domain. No TTL conversion or extra freshness limit is introduced.

Execution feedback message type is `character_agent_execution_feedback`, version `character-execution-feedback.v1`. Payload fields include `feedback_id`, `execution_contract_ref`, `plan_ref`, `step_ref`, `turn_id`, `actor_ref`, `binding_revision`, `connection_epoch`, `clock_domain`, `producer_ts`, `lifecycle`, local evidence and authority receipt/status. A single action uses its contract reference as `plan_ref` and `step:single` as `step_ref`. Composite feedback pins the existing plan id and a declared step id. The server resolves the contract from the original actor session and persists the receipt with the original session store.

Observer evidence is nested as `RawFactEvent.observer_evidence`, version `ue-observer.v1`. It contains `event_id`, `phenomenon_ref`, `observer_actor_ref`, `binding_revision`, `connection_epoch`, per-channel `sequence`, `sensor_channel`, `sample_result`, and `source_clock_domain`. Admission requires the existing authenticated actor scope and a current runtime snapshot with the same binding revision and epoch. Vision accepts `visible`, `not_visible` or `unknown`; hearing accepts `audible`, `not_audible` or `unknown`; spatial and gameplay channels accept `detected`, `not_detected` or `unknown`. An accepted observation is routed only to its named observer actor. Duplicate event ids replay only when the persistent receipt and its committed admission event agree; non-increasing sequence values are rejected. `ttl_ms` may remain unknown when absent. No default TTL or maximum is implied here.

Speech playback remains `character_agent_speech_playback_receipt`, version `character-speech-playback.v1`. It adds `speech_lease_ref`, `audio_ref`, `playback_observer_actor_ref`, `binding_revision`, `connection_epoch`, `clock_domain`, and `listener_reachability`. `audio_ref` is `audio:sha256:` followed by the SHA-256 hex digest of the exact base64 payload text held by the admitted response. The lease reference resolves to the response's speech lease reference or request id. A per-receiver playback receipt records playback evidence. `listener_reachability=unknown` remains valid and playback does not establish perception or comprehension. `playback_startup_failed` records a failure before playback starts.

## Data flow and acceptance limits

```mermaid
flowchart TD
  CAP[UE capability projection] --> AUTH[Credential actor-scope check]
  AUTH --> HOST[Existing host snapshot owner]
  HOST --> L3L4[Existing capability and L4 admission]
  OBS[UE observer sample] --> OAUTH[Actor binding, epoch, sequence admission]
  OAUTH --> PRIVATE[Named actor private percept path]
  FB[UE execution feedback] --> FOWNER[Existing L4 feedback admission]
  FOWNER --> FSTORE[Existing session event and receipt store]
  SPEECH[Per-listener playback evidence] --> SCOPE[Speaker and receiver session scope]
  SCOPE --> SSTORE[Existing session playback receipt owner]
```

These fixtures are the shared line 1/line 2 examples in `backend/tests/fixtures/character_agent_ue/`. Admission and replay are backend-verified. UE resource truth, local arbitration, audio device behavior, listener perception, model quality, production load, TTL policy, and performance thresholds require separate evidence and are not accepted by these fixtures.
