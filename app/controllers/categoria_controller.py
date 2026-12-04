from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.categoria import Categoria
from app.models.produto import Produto
from app.auth import get_admin


router = APIRouter(prefix="/categorias", tags=["Categorias"])
templates = Jinja2Templates(directory="app/templates")


def buscar_categoria(db: Session, categoria_id: int):
    return db.query(Categoria).filter(Categoria.id == categoria_id).first()


# ============================================================
# LISTAR CATEGORIAS
# ============================================================

@router.get("/", response_class=HTMLResponse)
def listar_categorias(
    request: Request,
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    categorias = db.query(Categoria).order_by(Categoria.nome).all()

    return templates.TemplateResponse(
        request,
        "categorias/index.html",
        {
            "request": request,
            "usuario": admin,
            "categorias": categorias
        }
    )


# ============================================================
# FORMULÁRIO NOVA CATEGORIA
# ============================================================

@router.get("/nova", response_class=HTMLResponse)
def form_nova_categoria(
    request: Request,
    admin=Depends(get_admin)
):
    return templates.TemplateResponse(
        request,
        "categorias/form.html",
        {
            "request": request,
            "usuario": admin,
            "editando": None,
            "valores": {}
        }
    )


# ============================================================
# CRIAR CATEGORIA
# ============================================================

@router.post("/nova")
def criar_categoria(
    request: Request,
    nome: str = Form(...),
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    nome = nome.strip()

    if not nome:
        return templates.TemplateResponse(
            request,
            "categorias/form.html",
            {
                "request": request,
                "usuario": admin,
                "editando": None,
                "valores": {"nome": nome},
                "erro": "Informe um nome para a categoria antes de salvar."
            },
            status_code=400
        )

    categoria_existente = (
        db.query(Categoria)
        .filter(Categoria.nome.ilike(nome))
        .first()
    )

    if categoria_existente:
        return templates.TemplateResponse(
            request,
            "categorias/form.html",
            {
                "request": request,
                "usuario": admin,
                "editando": None,
                "valores": {"nome": nome},
                "erro": "Esta categoria já existe. Escolha outro nome para evitar duplicidade."
            },
            status_code=400
        )

    categoria = Categoria(nome=nome, ativo=True)
    db.add(categoria)
    db.commit()

    return RedirectResponse(url="/categorias?criado=ok", status_code=303)


# ============================================================
# FORMULÁRIO EDITAR CATEGORIA
# IMPORTANTE: o template form.html usa a variável "editando".
# ============================================================

@router.get("/{categoria_id}/editar", response_class=HTMLResponse)
def form_editar_categoria(
    categoria_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    categoria = buscar_categoria(db, categoria_id)

    if not categoria:
        return RedirectResponse(url="/categorias?erro=nao_encontrada", status_code=303)

    return templates.TemplateResponse(
        request,
        "categorias/form.html",
        {
            "request": request,
            "usuario": admin,
            "editando": categoria,
            "valores": {}
        }
    )


# ============================================================
# SALVAR EDIÇÃO
# ============================================================

@router.post("/{categoria_id}/editar")
def editar_categoria(
    categoria_id: int,
    request: Request,
    nome: str = Form(...),
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    nome = nome.strip()
    categoria = buscar_categoria(db, categoria_id)

    if not categoria:
        return RedirectResponse(url="/categorias?erro=nao_encontrada", status_code=303)

    if not nome:
        return templates.TemplateResponse(
            request,
            "categorias/form.html",
            {
                "request": request,
                "usuario": admin,
                "editando": categoria,
                "valores": {"nome": nome},
                "erro": "Informe um nome para a categoria antes de salvar."
            },
            status_code=400
        )

    outra_categoria = (
        db.query(Categoria)
        .filter(
            Categoria.nome.ilike(nome),
            Categoria.id != categoria_id
        )
        .first()
    )

    if outra_categoria:
        return templates.TemplateResponse(
            request,
            "categorias/form.html",
            {
                "request": request,
                "usuario": admin,
                "editando": categoria,
                "valores": {"nome": nome},
                "erro": "Já existe uma categoria com esse nome. Escolha um nome diferente."
            },
            status_code=400
        )

    categoria.nome = nome
    db.commit()

    return RedirectResponse(url="/categorias?editado=ok", status_code=303)


# ============================================================
# ATIVAR / DESATIVAR CATEGORIA
# ============================================================

@router.post("/{categoria_id}/toggle-ativo")
def toggle_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    categoria = buscar_categoria(db, categoria_id)

    if not categoria:
        return RedirectResponse(url="/categorias?erro=nao_encontrada", status_code=303)

    # Mantém a regra atual: não desativa categoria com produtos vinculados.
    if categoria.ativo and categoria.produtos:
        return RedirectResponse(url="/categorias?erro=vinculo", status_code=303)

    categoria.ativo = not categoria.ativo
    db.commit()

    return RedirectResponse(url="/categorias", status_code=303)


# ============================================================
# EXCLUIR CATEGORIA
# Só permite excluir quando não existem produtos vinculados.
# Isso evita apagar ou deixar produtos sem categoria.
# ============================================================

@router.post("/{categoria_id}/excluir")
def excluir_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    admin=Depends(get_admin)
):
    categoria = buscar_categoria(db, categoria_id)

    if not categoria:
        return RedirectResponse(url="/categorias?erro=nao_encontrada", status_code=303)

    produtos_vinculados = (
        db.query(Produto)
        .filter(Produto.categoria_id == categoria_id)
        .count()
    )

    if produtos_vinculados > 0:
        return RedirectResponse(url="/categorias?erro=excluir_vinculo", status_code=303)

    db.delete(categoria)
    db.commit()

    return RedirectResponse(url="/categorias?excluido=ok", status_code=303)
