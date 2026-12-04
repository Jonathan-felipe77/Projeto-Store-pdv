"""Rotas de cadastro e gerenciamento de produtos da M&J Store."""

from __future__ import annotations

import logging
import re
import unicodedata
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import get_admin, get_usuario_logado
from app.database import get_db
from app.models.categoria import Categoria
from app.models.produto import Produto

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = BASE_DIR / "app" / "templates"
STATIC_DIR = BASE_DIR / "app" / "static"
IMAGE_DIR = STATIC_DIR / "img"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

router = APIRouter(prefix="/produtos", tags=["Produtos"])
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
EXTENSOES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}


def buscar_categorias(db: Session):
    return db.query(Categoria).order_by(Categoria.nome.asc()).all()


def _parse_preco(valor: str) -> float:
    """Aceita tanto 199.90 quanto 199,90."""
    texto = str(valor or "").strip().replace("R$", "").replace(" ", "")
    if not texto:
        raise ValueError("Informe o preço do produto.")

    if "," in texto:
        # Formato brasileiro: 1.299,90 -> 1299.90
        texto = texto.replace(".", "").replace(",", ".")

    try:
        numero = Decimal(texto)
    except InvalidOperation as exc:
        raise ValueError("Digite um preço válido. Exemplo: 199,90.") from exc

    if not numero.is_finite() or numero < 0:
        raise ValueError("O preço não pode ser negativo.")
    return float(numero)


def _parse_estoque(valor: str) -> int:
    try:
        quantidade = int(str(valor).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError("Informe uma quantidade inteira para o estoque.") from exc
    if quantidade < 0:
        raise ValueError("O estoque não pode ser negativo.")
    return quantidade


def _parse_categoria(valor: str | int | None) -> int | None:
    texto = str(valor or "").strip()
    if not texto or texto == "0":
        return None
    try:
        categoria_id = int(texto)
    except ValueError as exc:
        raise ValueError("Selecione uma categoria válida.") from exc
    if categoria_id <= 0:
        return None
    return categoria_id


def _normalizar_texto(valor: str | None) -> str:
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    texto = "".join(caractere for caractere in texto if not unicodedata.combining(caractere))
    return texto.casefold().strip()


def _eh_produto_conjunto(nome: str) -> bool:
    """Identifica nomes como 'Conjunto Adidas Preto' ou 'Conjuntos Nike'."""
    normalizado = _normalizar_texto(nome)
    return re.search(r"(?<![a-z0-9])conjuntos?(?![a-z0-9])", normalizado) is not None


def _obter_categoria_conjuntos(db: Session) -> Categoria:
    """Obtém/cria a categoria Conjuntos e consolida variações de escrita."""
    categorias = db.query(Categoria).all()
    correspondentes = [
        categoria for categoria in categorias
        if _normalizar_texto(categoria.nome) in {"conjunto", "conjuntos"}
    ]

    if not correspondentes:
        categoria = Categoria(nome="Conjuntos", ativo=True)
        db.add(categoria)
        db.flush()
        return categoria

    # Prefere o nome plural já padronizado; caso não exista, usa o menor ID.
    categoria = next(
        (item for item in correspondentes if item.nome == "Conjuntos"),
        sorted(correspondentes, key=lambda item: item.id)[0],
    )

    # Se houver categorias duplicadas (ex.: Conjunto e conjuntos),
    # move os produtos para a principal antes de remover as duplicadas.
    for duplicada in correspondentes:
        if duplicada.id == categoria.id:
            continue
        db.query(Produto).filter(Produto.categoria_id == duplicada.id).update(
            {Produto.categoria_id: categoria.id}, synchronize_session=False
        )
        db.delete(duplicada)

    categoria.nome = "Conjuntos"
    categoria.ativo = True
    db.flush()
    return categoria


async def _salvar_imagem(imagem: UploadFile | None) -> str | None:
    """Salva fotos novas na única pasta física de imagens do projeto."""
    if not imagem or not imagem.filename:
        return None

    extensao = Path(imagem.filename).suffix.lower()
    if extensao not in EXTENSOES_PERMITIDAS:
        raise ValueError("Formato de imagem inválido. Use JPG, JPEG, PNG ou WEBP.")

    conteudo = await imagem.read()
    if not conteudo:
        raise ValueError("A imagem selecionada está vazia. Escolha outra foto.")

    nome_seguro = f"produto_{uuid.uuid4().hex}{extensao}"
    destino = IMAGE_DIR / nome_seguro
    destino.write_bytes(conteudo)
    return f"img/{nome_seguro}"


def _remover_imagem(imagem_path: str | None) -> None:
    """Remove somente arquivos dentro de app/static, sem aceitar caminhos externos."""
    if not imagem_path:
        return

    relativo = str(imagem_path).replace("\\", "/").strip()
    for prefixo in ("/static/", "static/", "app/static/"):
        if relativo.startswith(prefixo):
            relativo = relativo[len(prefixo):]
            break

    try:
        destino = (STATIC_DIR / relativo).resolve()
        destino.relative_to(STATIC_DIR.resolve())
        if destino.is_file():
            destino.unlink()
    except (OSError, ValueError):
        logger.warning("Não foi possível remover a imagem antiga: %s", imagem_path)


def _form_produto(
    request: Request,
    admin,
    categorias,
    *,
    valores: dict | None = None,
    erro: str | None = None,
    editando: Produto | None = None,
    status_code: int = 200,
):
    return templates.TemplateResponse(
        request,
        "produtos/form.html",
        {
            "request": request,
            "usuario": admin,
            "editando": editando,
            "categorias": categorias,
            "valores": valores or {},
            "erro": erro,
        },
        status_code=status_code,
    )


@router.get("/")
def listar_produtos(
    request: Request,
    busca: str = "",
    categoria_id: int = 0,
    db: Session = Depends(get_db),
    usuario=Depends(get_usuario_logado),
):
    query = db.query(Produto).filter(Produto.ativo.is_(True))
    if busca.strip():
        query = query.filter(Produto.nome.ilike(f"%{busca.strip()}%"))
    if categoria_id:
        query = query.filter(Produto.categoria_id == categoria_id)

    produtos = query.order_by(Produto.nome.asc()).all()
    return templates.TemplateResponse(
        request,
        "produtos/index.html",
        {
            "request": request,
            "usuario": usuario,
            "produtos": produtos,
            "categorias": buscar_categorias(db),
            "busca": busca,
            "categoria_id": categoria_id,
        },
    )


@router.get("/novo")
def form_novo_produto(
    request: Request,
    db: Session = Depends(get_db),
    admin=Depends(get_admin),
):
    return _form_produto(request, admin, buscar_categorias(db))


@router.post("/novo")
async def criar_produto(
    request: Request,
    nome: str = Form(...),
    preco: str = Form(...),
    estoque_atual: str = Form(...),
    categoria_id: str = Form(""),
    imagem: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    admin=Depends(get_admin),
):
    categorias = buscar_categorias(db)
    valores = {
        "nome": (nome or "").strip(),
        "preco": preco,
        "estoque_atual": estoque_atual,
        "categoria_id": categoria_id,
    }

    nome_limpo = (nome or "").strip()
    if not nome_limpo:
        return _form_produto(
            request, admin, categorias, valores=valores,
            erro="Informe o nome do produto para continuar.", status_code=400,
        )
    if len(nome_limpo) > 150:
        return _form_produto(
            request, admin, categorias, valores=valores,
            erro="O nome do produto deve ter no máximo 150 caracteres.", status_code=400,
        )

    try:
        preco_numero = _parse_preco(preco)
        estoque_numero = _parse_estoque(estoque_atual)
        categoria_id_numero = _parse_categoria(categoria_id)
    except ValueError as exc:
        return _form_produto(
            request, admin, categorias, valores=valores,
            erro=str(exc), status_code=400,
        )

    categoria = None
    if _eh_produto_conjunto(nome_limpo):
        # Produtos identificados como conjuntos são sempre vinculados à
        # categoria Conjuntos, mesmo que a categoria antiga esteja errada.
        categoria = _obter_categoria_conjuntos(db)
        categoria_id_numero = categoria.id
        valores["categoria_id"] = str(categoria.id)
    elif categoria_id_numero is not None:
        categoria = db.query(Categoria).filter(Categoria.id == categoria_id_numero).first()
        if not categoria:
            return _form_produto(
                request, admin, categorias, valores=valores,
                erro="A categoria selecionada não existe mais. Atualize a página e escolha outra.",
                status_code=400,
            )

    # Um produto inativo com o mesmo nome é reativado, em vez de bloquear o cadastro.
    existente = (
        db.query(Produto)
        .filter(func.lower(func.trim(Produto.nome)) == nome_limpo.lower())
        .first()
    )
    if existente and existente.ativo:
        return _form_produto(
            request, admin, categorias, valores=valores,
            erro="Já existe um produto ativo com esse nome. Altere o nome ou edite o produto existente.",
            status_code=400,
        )

    nova_imagem = None
    try:
        nova_imagem = await _salvar_imagem(imagem)

        if existente:
            existente.nome = nome_limpo
            existente.preco = preco_numero
            existente.estoque_atual = estoque_numero
            existente.categoria_id = categoria.id if categoria else None
            existente.ativo = True
            if nova_imagem:
                _remover_imagem(existente.imagem_path)
                existente.imagem_path = nova_imagem
            produto = existente
        else:
            produto = Produto(
                nome=nome_limpo,
                preco=preco_numero,
                estoque_atual=estoque_numero,
                categoria_id=categoria.id if categoria else None,
                imagem_path=nova_imagem,
                ativo=True,
            )
            db.add(produto)

        db.commit()
        db.refresh(produto)
    except ValueError as exc:
        db.rollback()
        if nova_imagem:
            _remover_imagem(nova_imagem)
        return _form_produto(
            request, admin, categorias, valores=valores,
            erro=str(exc), status_code=400,
        )
    except SQLAlchemyError:
        db.rollback()
        if nova_imagem:
            _remover_imagem(nova_imagem)
        logger.exception("Falha ao cadastrar produto")
        return _form_produto(
            request, admin, categorias, valores=valores,
            erro="Não foi possível salvar o produto no banco de dados. Confira os dados e tente novamente. Se continuar, envie o erro do terminal.",
            status_code=500,
        )

    destino = "/produtos/?criado=ok&reativado=1" if existente else "/produtos/?criado=ok"
    return RedirectResponse(url=destino, status_code=303)


@router.get("/checkout", response_class=HTMLResponse)
def checkout(request: Request, usuario=Depends(get_usuario_logado)):
    return templates.TemplateResponse(
        request,
        "produtos/checkout.html",
        {"request": request, "usuario": usuario},
    )


@router.get("/{produto_id}")
def detalhe_produto(
    produto_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario=Depends(get_usuario_logado),
):
    produto = db.query(Produto).filter(
        Produto.id == produto_id,
        Produto.ativo.is_(True),
    ).first()
    if not produto:
        return RedirectResponse(url="/produtos/", status_code=303)
    return templates.TemplateResponse(
        request,
        "produtos/detalhe.html",
        {"request": request, "usuario": usuario, "produto": produto},
    )


@router.get("/{produto_id}/editar")
def form_editar_produto(
    produto_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin=Depends(get_admin),
):
    produto = db.query(Produto).filter(Produto.id == produto_id).first()
    if not produto:
        return RedirectResponse(url="/produtos/", status_code=303)
    return _form_produto(request, admin, buscar_categorias(db), editando=produto)


@router.post("/{produto_id}/editar")
async def editar_produto(
    produto_id: int,
    request: Request,
    nome: str = Form(...),
    preco: str = Form(...),
    estoque_atual: str = Form(...),
    categoria_id: str = Form(""),
    imagem: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    admin=Depends(get_admin),
):
    categorias = buscar_categorias(db)
    produto = db.query(Produto).filter(Produto.id == produto_id).first()
    if not produto:
        return RedirectResponse(url="/produtos/", status_code=303)

    valores = {
        "nome": (nome or "").strip(),
        "preco": preco,
        "estoque_atual": estoque_atual,
        "categoria_id": categoria_id,
    }
    nome_limpo = (nome or "").strip()
    if not nome_limpo:
        return _form_produto(request, admin, categorias, editando=produto,
                             valores=valores, erro="Informe o nome do produto.", status_code=400)
    if len(nome_limpo) > 150:
        return _form_produto(request, admin, categorias, editando=produto,
                             valores=valores, erro="O nome deve ter no máximo 150 caracteres.", status_code=400)

    try:
        preco_numero = _parse_preco(preco)
        estoque_numero = _parse_estoque(estoque_atual)
        categoria_id_numero = _parse_categoria(categoria_id)
    except ValueError as exc:
        return _form_produto(request, admin, categorias, editando=produto,
                             valores=valores, erro=str(exc), status_code=400)

    conflito = db.query(Produto).filter(
        func.lower(func.trim(Produto.nome)) == nome_limpo.lower(),
        Produto.id != produto_id,
        Produto.ativo.is_(True),
    ).first()
    if conflito:
        return _form_produto(request, admin, categorias, editando=produto,
                             valores=valores,
                             erro="Outro produto ativo já utiliza esse nome.", status_code=400)

    categoria = None
    if _eh_produto_conjunto(nome_limpo):
        categoria = _obter_categoria_conjuntos(db)
        categoria_id_numero = categoria.id
        valores["categoria_id"] = str(categoria.id)
    elif categoria_id_numero is not None:
        categoria = db.query(Categoria).filter(Categoria.id == categoria_id_numero).first()
        if not categoria:
            return _form_produto(request, admin, categorias, editando=produto,
                                 valores=valores,
                                 erro="A categoria selecionada não existe mais. Escolha outra.", status_code=400)

    nova_imagem = None
    try:
        nova_imagem = await _salvar_imagem(imagem)
        produto.nome = nome_limpo
        produto.preco = preco_numero
        produto.estoque_atual = estoque_numero
        produto.categoria_id = categoria.id if categoria else None
        produto.ativo = True
        if nova_imagem:
            imagem_antiga = produto.imagem_path
            produto.imagem_path = nova_imagem
        else:
            imagem_antiga = None
        db.commit()
        db.refresh(produto)
        if imagem_antiga:
            _remover_imagem(imagem_antiga)
    except ValueError as exc:
        db.rollback()
        if nova_imagem:
            _remover_imagem(nova_imagem)
        return _form_produto(request, admin, categorias, editando=produto,
                             valores=valores, erro=str(exc), status_code=400)
    except SQLAlchemyError:
        db.rollback()
        if nova_imagem:
            _remover_imagem(nova_imagem)
        logger.exception("Falha ao editar produto %s", produto_id)
        return _form_produto(request, admin, categorias, editando=produto,
                             valores=valores,
                             erro="Não foi possível salvar as alterações. Confira os dados e tente novamente.",
                             status_code=500)

    return RedirectResponse(url=f"/produtos/{produto_id}/sucesso", status_code=303)


@router.get("/{produto_id}/sucesso")
def produto_editado_sucesso(
    produto_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin=Depends(get_admin),
):
    produto = db.query(Produto).filter(Produto.id == produto_id).first()
    if not produto:
        return RedirectResponse(url="/produtos/", status_code=303)
    return templates.TemplateResponse(
        request,
        "produtos/sucesso.html",
        {"request": request, "usuario": admin, "produto": produto},
    )


@router.post("/{produto_id}/desativar")
def desativar_produto(
    produto_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_admin),
):
    produto = db.query(Produto).filter(Produto.id == produto_id).first()
    if produto:
        produto.ativo = False
        db.commit()
    return RedirectResponse(url="/produtos/?desativado=ok", status_code=303)
