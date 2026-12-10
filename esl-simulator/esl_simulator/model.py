from dataclasses import dataclass
from math import isfinite


class PayloadError(ValueError):
    """Conteúdo inválido."""


class ConflictError(ValueError):
    """Código ou versão incompatível com a etiqueta."""


def normalize_code(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Código do dispositivo não pode ser vazio.")
    return value.strip().upper()


@dataclass(frozen=True)
class Product:
    codigo_barras: str
    nome: str
    preco: int | float


class LabelModel:
    def __init__(self, codigo: str):
        self.codigo = normalize_code(codigo)
        self.produto: Product | None = None
        self.versao: int | None = None

    @property
    def aguardando_atualizacao(self) -> bool:
        return self.versao is None

    def apply(self, payload: object) -> bool:
        """Aplica objeto JSON decodificado; False indica repetição idempotente.

        Compara apenas campos contratuais, preservando strings literalmente.
        Não emite ACK: uma futura View ainda precisa concluir a renderização.
        Toda validação ocorre antes de modificar o estado.
        """
        if not isinstance(payload, dict):
            raise PayloadError("Payload deve ser um objeto JSON.")
        codigo = payload.get("codigoDispositivo")
        if not isinstance(codigo, str) or not codigo:
            raise PayloadError("codigoDispositivo deve ser uma string não vazia.")
        versao = payload.get("versao")
        if type(versao) is not int or versao < 0:
            raise PayloadError("versao deve ser um inteiro não negativo.")
        if "produto" not in payload:
            raise PayloadError("Campo produto é obrigatório (objeto ou null).")
        raw = payload["produto"]
        produto = None
        if raw is not None:
            if not isinstance(raw, dict):
                raise PayloadError("produto deve ser objeto ou null.")
            for field in ("codigoBarras", "nome"):
                if not isinstance(raw.get(field), str) or not raw[field]:
                    raise PayloadError(f"{field} deve ser uma string não vazia.")
            preco = raw.get("preco")
            if (type(preco) not in (int, float) or preco < 0
                    or (type(preco) is float and not isfinite(preco))):
                raise PayloadError("preco deve ser um número finito não negativo.")
            produto = Product(raw["codigoBarras"], raw["nome"], preco)
        if codigo != self.codigo:
            raise ConflictError("Código pertence a outro dispositivo.")
        if self.versao is not None:
            if versao < self.versao:
                raise ConflictError("Versão anterior à última aplicada.")
            if versao == self.versao:
                if produto != self.produto:
                    raise ConflictError("Mesma versão com conteúdo divergente.")
                return False
        self.produto = produto
        self.versao = versao
        return True
