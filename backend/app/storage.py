import os
import uuid

from azure.storage.blob import BlobServiceClient, ContentSettings


def _get_client() -> tuple[BlobServiceClient, str]:
    conn_str = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
    container = os.environ["BLOB_CONTAINER"]
    return BlobServiceClient.from_connection_string(conn_str), container


def ensure_container() -> None:
    """Create the blob container if it doesn't exist. Safe to call repeatedly."""
    from azure.core.exceptions import ResourceExistsError
    client, container = _get_client()
    try:
        client.create_container(container)
    except ResourceExistsError:
        pass


def upload_blob(filename: str, data: bytes, content_type: str = "image/png") -> str:
    """Upload bytes to blob storage and return the blob path."""
    client, container = _get_client()
    blob_name = f"stamps/{uuid.uuid4()}/{filename}"
    blob_client = client.get_blob_client(container=container, blob=blob_name)
    blob_client.upload_blob(
        data,
        overwrite=True,
        content_settings=ContentSettings(content_type=content_type),
    )
    return blob_name


def download_blob(blob_path: str) -> bytes:
    """Download blob bytes from storage."""
    client, container = _get_client()
    blob_client = client.get_blob_client(container=container, blob=blob_path)
    return blob_client.download_blob().readall()


def download_blob_with_type(blob_path: str) -> tuple[bytes, str]:
    """Download blob bytes plus its stored content-type (for HTTP serving)."""
    client, container = _get_client()
    blob_client = client.get_blob_client(container=container, blob=blob_path)
    downloader = blob_client.download_blob()
    settings = getattr(downloader.properties, "content_settings", None)
    content_type = getattr(settings, "content_type", None) or "application/octet-stream"
    return downloader.readall(), content_type
