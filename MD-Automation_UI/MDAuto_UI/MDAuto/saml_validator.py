"""
SAML response signature validation against PingID certificates hosted in Azure Blob Storage.

Certificates are expected to be PEM-encoded and stored in the 'certs' blob container.
The blob name is configured via the PING_CERT_BLOB environment variable (default: 'ping-signing.pem').
Certificates are cached in-process and refreshed every CERT_CACHE_TTL_SECONDS seconds.

Implemented using lxml + cryptography only — no signxml dependency.
"""

import base64
import copy
import hashlib
import logging
import threading
from datetime import datetime, timedelta

from azure.storage.blob import BlobServiceClient
from cryptography.exceptions import InvalidSignature as _CryptoInvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.x509 import load_pem_x509_certificate
from lxml import etree

logger = logging.getLogger(__name__)

# How long to keep a downloaded certificate in the in-process cache before re-fetching.
CERT_CACHE_TTL_SECONDS = 3600

_cert_cache: dict = {}
_cert_cache_lock = threading.Lock()

# XML namespace constants
_DS = "http://www.w3.org/2000/09/xmldsig#"

# Signature algorithm URI → cryptography hash object factory
_SIG_ALGORITHMS: dict[str, hashes.HashAlgorithm] = {
    "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256": hashes.SHA256(),
    "http://www.w3.org/2001/04/xmldsig-more#rsa-sha384": hashes.SHA384(),
    "http://www.w3.org/2001/04/xmldsig-more#rsa-sha512": hashes.SHA512(),
    "http://www.w3.org/2000/09/xmldsig#rsa-sha1": hashes.SHA1(),
}

# Digest algorithm URI → hashlib constructor
_DIGEST_ALGORITHMS = {
    "http://www.w3.org/2001/04/xmlenc#sha256": hashlib.sha256,
    "http://www.w3.org/2001/04/xmldsig-more#sha384": hashlib.sha384,
    "http://www.w3.org/2001/04/xmlenc#sha512": hashlib.sha512,
    "http://www.w3.org/2000/09/xmldsig#sha1": hashlib.sha1,
}


class InvalidSignature(Exception):
    """Raised when SAML XML digital signature verification fails."""


# ---------------------------------------------------------------------------
# Azure Blob helpers
# ---------------------------------------------------------------------------

def _build_blob_service_client(sa_account: str, sa_account_key: str) -> BlobServiceClient:
    account_url = f"https://{sa_account}.blob.core.windows.net"
    return BlobServiceClient(
        account_url=account_url,
        credential={"account_name": sa_account, "account_key": sa_account_key},
    )


def get_ping_certificate(
    sa_account: str,
    sa_account_key: str,
    blob_name: str,
    container: str = "certs",
) -> bytes:
    """Download and cache the PingID signing certificate from Azure Blob Storage.

    Parameters
    ----------
    sa_account:     Azure Storage account name (from key.sa_account).
    sa_account_key: Azure Storage account key (from key.sa_account_key).
    blob_name:      Name of the PEM blob, e.g. ``'ping-signing.pem'``.
    container:      Blob container name (default ``'certs'``).

    Returns
    -------
    PEM-encoded certificate bytes.

    Raises
    ------
    azure.core.exceptions.ResourceNotFoundError
        If the blob does not exist in the container.
    """
    cache_key = f"{container}/{blob_name}"

    with _cert_cache_lock:
        entry = _cert_cache.get(cache_key)
        if entry and datetime.now() < entry["expires"]:
            logger.debug("Using cached PingID certificate for %s", cache_key)
            return entry["cert"]

    logger.info("Downloading PingID signing certificate from blob %s/%s", container, blob_name)
    client = _build_blob_service_client(sa_account, sa_account_key)
    blob_client = client.get_blob_client(container=container, blob=blob_name)
    cert_bytes: bytes = blob_client.download_blob().readall()

    with _cert_cache_lock:
        _cert_cache[cache_key] = {
            "cert": cert_bytes,
            "expires": datetime.now() + timedelta(seconds=CERT_CACHE_TTL_SECONDS),
        }

    logger.info("PingID certificate downloaded and cached (%d bytes)", len(cert_bytes))
    return cert_bytes


def invalidate_cert_cache() -> None:
    """Force the next request to re-download the certificate from Azure Blob."""
    with _cert_cache_lock:
        _cert_cache.clear()
    logger.info("PingID certificate cache cleared")


# ---------------------------------------------------------------------------
# XML signature verification
# ---------------------------------------------------------------------------

def _c14n(element, exclusive: bool = True, inclusive_ns_prefixes=None) -> bytes:
    """Return the exclusive-C14N serialisation of *element*."""
    return etree.tostring(
        element,
        method="c14n",
        exclusive=exclusive,
        with_comments=False,
        inclusive_ns_prefixes=inclusive_ns_prefixes,
    )


def _strip_signature(element):
    """Return a deep copy of *element* with any direct ds:Signature children removed."""
    el = copy.deepcopy(element)
    for sig in el.findall(f"{{{_DS}}}Signature"):
        el.remove(sig)
    return el


def _find_by_id(root, id_value: str):
    """Locate an element whose ID / Id / id attribute equals *id_value*."""
    for attr in ("ID", "Id", "id"):
        matches = root.xpath(f"//*[@{attr}=$id_value]", id_value=id_value)
        if matches:
            return matches[0]
    raise InvalidSignature(f"Cannot resolve reference URI '#{ id_value }'")


def _apply_transforms(element, transforms_elem) -> bytes:
    """Apply XML-DSIG transforms and return the resulting canonical bytes."""
    exclusive = True  # PingID default; will be overridden by explicit C14N transform
    inclusive_ns_prefixes = None

    if transforms_elem is not None:
        for t in transforms_elem.findall(f"{{{_DS}}}Transform"):
            alg = t.get("Algorithm", "")
            if alg == "http://www.w3.org/2000/09/xmldsig#enveloped-signature":
                element = _strip_signature(element)
            elif "xml-exc-c14n" in alg or "exc-c14n" in alg:
                exclusive = True
                inc = t.find("{http://www.w3.org/2001/10/xml-exc-c14n#}InclusiveNamespaces")
                if inc is not None:
                    inclusive_ns_prefixes = inc.get("PrefixList", "").split() or None
            elif "REC-xml-c14n" in alg:
                exclusive = False

    return _c14n(element, exclusive=exclusive, inclusive_ns_prefixes=inclusive_ns_prefixes)


def _get_alg(elem) -> str:
    """Return the Algorithm attribute of *elem*, or empty string if absent or None."""
    return (elem.get("Algorithm") or "") if elem is not None else ""


def _verify_reference(root, ref) -> None:
    """Verify the digest of a single ds:Reference element."""
    uri = ref.get("URI", "")
    if uri.startswith("#"):
        ref_elem = _find_by_id(root, uri[1:])
    elif uri == "":
        ref_elem = root
    else:
        raise InvalidSignature(f"External Reference URIs are not supported: {uri!r}")

    canonical_ref = _apply_transforms(ref_elem, ref.find(f"{{{_DS}}}Transforms"))

    digest_alg_uri = _get_alg(ref.find(f"{{{_DS}}}DigestMethod"))
    digest_fn = _DIGEST_ALGORITHMS.get(digest_alg_uri)
    if digest_fn is None:
        raise InvalidSignature(f"Unsupported DigestMethod algorithm: {digest_alg_uri!r}")

    computed = base64.b64encode(digest_fn(canonical_ref).digest()).decode()
    digest_value_elem = ref.find(f"{{{_DS}}}DigestValue")
    expected = (digest_value_elem.text or "").strip() if digest_value_elem is not None else ""
    if computed != expected:
        raise InvalidSignature(
            f"Reference digest mismatch for {uri!r}: computed {computed!r} != expected {expected!r}"
        )


def validate_saml_response(saml_xml: str, cert_pem: bytes) -> None:
    """Verify the XML digital signature of a SAML response.

    Parameters
    ----------
    saml_xml:  Decoded (UTF-8) SAML response XML string.
    cert_pem:  PEM-encoded X.509 certificate bytes of the trusted IdP (PingID).

    Raises
    ------
    InvalidSignature
        If the signature is absent, malformed, or does not verify against *cert_pem*.
    ValueError
        If *saml_xml* cannot be parsed as XML.
    """
    try:
        parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
        root = etree.fromstring(saml_xml.encode("utf-8"), parser=parser)
    except etree.XMLSyntaxError as exc:
        raise ValueError(f"SAML response is not valid XML: {exc}") from exc

    public_key = load_pem_x509_certificate(cert_pem).public_key()

    sig_elem = root.find(f".//{{{_DS}}}Signature")
    if sig_elem is None:
        raise InvalidSignature("No <ds:Signature> element found in SAML response")

    signed_info = sig_elem.find(f"{{{_DS}}}SignedInfo")
    sig_value_elem = sig_elem.find(f"{{{_DS}}}SignatureValue")
    if signed_info is None or sig_value_elem is None:
        raise InvalidSignature("Malformed <ds:Signature>: missing SignedInfo or SignatureValue")

    sig_alg_uri = _get_alg(signed_info.find(f"{{{_DS}}}SignatureMethod"))
    hash_algo = _SIG_ALGORITHMS.get(sig_alg_uri)
    if hash_algo is None:
        raise InvalidSignature(f"Unsupported SignatureMethod algorithm: {sig_alg_uri!r}")

    c14n_alg = _get_alg(signed_info.find(f"{{{_DS}}}CanonicalizationMethod"))
    signed_info_exclusive = "exc-c14n" in c14n_alg or "xml-exc-c14n" in c14n_alg

    for ref in signed_info.findall(f"{{{_DS}}}Reference"):
        _verify_reference(root, ref)

    canonical_signed_info = _c14n(signed_info, exclusive=signed_info_exclusive)
    sig_bytes = base64.b64decode((sig_value_elem.text or "").strip())

    try:
        public_key.verify(sig_bytes, canonical_signed_info, padding.PKCS1v15(), hash_algo)
    except _CryptoInvalidSignature as exc:
        raise InvalidSignature(f"SAML signature cryptographic verification failed: {exc}") from exc

