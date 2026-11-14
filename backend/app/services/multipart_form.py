"""In-memory multipart encoding for provider uploads."""
import uuid


def encode_multipart(fields: dict[str, str], files: dict[str, tuple[str, str, bytes]]) -> tuple[bytes, str]:
    boundary = "speech-" + uuid.uuid4().hex
    chunks = []
    for name, value in fields.items():
        chunks.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n').encode())
    for name, (filename, media_type, content) in files.items():
        chunks.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                       f'Content-Type: {media_type}\r\n\r\n').encode() + content + b"\r\n")
    chunks.append(f'--{boundary}--\r\n'.encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"
