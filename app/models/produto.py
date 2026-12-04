# Modelo de produtos da M&J Store
from pathlib import Path
from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Produto(Base):
    __tablename__ = "produtos"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    nome = Column(String(150), nullable=False, index=True)
    preco = Column(Float, nullable=False, default=0.0)
    estoque_atual = Column(Integer, nullable=False, default=0)
    ativo = Column(Boolean, default=True)
    imagem_path = Column(String(255), nullable=True)
    categoria_id = Column(Integer, ForeignKey("categorias.id", ondelete="SET NULL"), nullable=True)
    categoria = relationship("Categoria", back_populates="produtos")

    @property
    def imagem_url(self):
        """Retorna a URL correta da foto, mesmo para caminhos antigos do banco."""
        valor = (self.imagem_path or "").strip()
        if not valor:
            return None

        if valor.startswith(("https://", "http://")):
            return valor

        # O projeto usa uma única pasta física para fotos: app/static/img.
        static_dir = Path(__file__).resolve().parents[1] / "static"
        img_dir = static_dir / "img"
        normalizado = valor.replace("\\", "/").strip()

        # Retira prefixos que aparecem em registros antigos.
        for prefixo in ("/static/", "static/", "app/static/"):
            if normalizado.startswith(prefixo):
                normalizado = normalizado[len(prefixo):]
                break

        candidatos = []
        caminho_relativo = Path(normalizado)
        if not caminho_relativo.is_absolute():
            candidatos.append(static_dir / caminho_relativo)

        # Compatibilidade com os registros antigos que apontavam para uploads/,
        # caminhos absolutos do Windows ou caminhos que já não existem.
        nome_arquivo = normalizado.rsplit("/", 1)[-1]
        if nome_arquivo:
            candidatos.append(img_dir / nome_arquivo)

        for candidato in candidatos:
            try:
                resolvido = candidato.resolve()
                resolvido.relative_to(static_dir.resolve())
            except (OSError, ValueError):
                continue
            if resolvido.is_file():
                relativo = resolvido.relative_to(static_dir.resolve()).as_posix()
                return f"/static/{relativo}"

        return None

    @property
    def estoque_baixo(self):
        return self.estoque_atual <= 10
