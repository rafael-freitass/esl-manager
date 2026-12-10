import argparse
from dataclasses import dataclass
from ipaddress import ip_address
from urllib.parse import urlsplit

from .model import normalize_code


@dataclass(frozen=True)
class Config:
    codigo: str | None
    porta: int
    manager_url: str
    listen_host: str
    advertise_host: str


def _port(value: str) -> int:
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("Porta deve ser um inteiro.") from None
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("Porta deve estar entre 1 e 65535.")
    return port


def _origin(value: str) -> str:
    try:
        url = urlsplit(value)
        valid = (url.scheme == "http" and url.hostname
                 and url.username is None and url.password is None
                 and url.path in ("", "/") and not url.query and not url.fragment
                 and (url.port is None or 1 <= url.port <= 65535)
                 and not any(c.isspace() for c in value)
                 and "?" not in value and "#" not in value)
    except ValueError:
        valid = False
    if not valid:
        raise argparse.ArgumentTypeError("Informe somente a origem HTTP do manager, sem rota.")
    return value.rstrip("/")


def _host(value: str) -> str:
    value = value.strip()
    if not value or any(c.isspace() for c in value) or any(c in value for c in "/?#@"):
        raise argparse.ArgumentTypeError("Host deve ser um IP ou nome, sem URL ou rota.")
    try:
        ip_address(value)
    except ValueError:
        if ":" in value:
            raise argparse.ArgumentTypeError("Não inclua porta no host.") from None
    return value


def parse_args(argv: list[str] | None = None) -> Config:
    parser = argparse.ArgumentParser(description="ESL Simulator — uma etiqueta por processo.")
    parser.add_argument("--codigo", type=normalize_code, help="Código inicial opcional; pode ser definido na janela.")
    parser.add_argument("--porta", required=True, type=_port)
    parser.add_argument("--manager-url", default="http://127.0.0.1:8080", type=_origin)
    parser.add_argument("--listen-host", default="127.0.0.1", type=_host)
    parser.add_argument("--advertise-host", default="127.0.0.1", type=_host)
    args = parser.parse_args(argv)
    try:
        advertised = ip_address(args.advertise_host)
    except ValueError:
        advertised = None
    if advertised is not None and advertised.is_unspecified:
        parser.error("Não é permitido anunciar 0.0.0.0 ou ::; use um endereço alcançável.")
    try:
        listening = ip_address(args.listen_host)
    except ValueError:
        listening = None
    # Só rejeita incompatibilidades comprováveis sem resolução DNS ou rede.
    if listening is not None and advertised is not None:
        if listening.version != advertised.version or (
            not listening.is_unspecified and listening != advertised
        ):
            parser.error("Endereço anunciado incompatível com a interface de escuta.")
    return Config(**vars(args))
