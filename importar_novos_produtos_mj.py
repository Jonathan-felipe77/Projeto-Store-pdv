from pathlib import Path
from sqlalchemy import func
from app.database import SessionLocal
from app.models.categoria import Categoria
from app.models.produto import Produto

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "app" / "static" / "uploads"
ITENS = [
    ('Conjunto Adidas Preto', 'Conjuntos', 'conjunto_adidas_preto.webp'),
    ('Camiseta Motorsport Azul', 'Camisetas', 'camiseta_motorsport_azul.webp'),
    ('Camiseta Puma Preta', 'Camisetas', 'camiseta_puma_preta.webp'),
    ('Camisa Polo Listrada Preta', 'Camisetas', 'camisa_polo_listrada_preta.webp'),
    ('Camiseta Preta Estampada', 'Camisetas', 'camiseta_preta_estampada.webp'),
    ('Camisa Polo Listrada Azul', 'Camisetas', 'camisa_polo_listrada_azul.webp'),
    ('Tênis Esportivo Preto e Branco 1', 'Tênis', 'tenis_esportivo_preto_branco_1.webp'),
    ('Tênis Esportivo Preto e Branco 2', 'Tênis', 'tenis_esportivo_preto_branco_2.webp'),
    ('Tênis Nike Preto e Branco', 'Tênis', 'tenis_nike_preto_branco.webp'),
    ('Tênis Puma Preto e Vermelho', 'Tênis', 'tenis_puma_preto_vermelho.webp'),
 ]

def main():
    db = SessionLocal()
    criados = 0
    ignorados = 0
    try:
        categorias = {}
        for nome in sorted({item[1] for item in ITENS}):
            categoria = db.query(Categoria).filter(func.lower(Categoria.nome) == nome.lower()).first()
            if categoria is None:
                categoria = Categoria(nome=nome, ativo=True)
                db.add(categoria)
                db.flush()
            else:
                categoria.ativo = True
            categorias[nome] = categoria

        for nome, categoria_nome, arquivo in ITENS:
            imagem = UPLOADS / arquivo
            if not imagem.is_file():
                print(f"[AVISO] Imagem não encontrada: {arquivo}")
                ignorados += 1
                continue
            existente = db.query(Produto).filter(func.lower(Produto.nome) == nome.lower()).first()
            if existente:
                print(f"[JÁ EXISTE] {nome}")
                ignorados += 1
                continue
            db.add(Produto(nome=nome, preco=0.0, estoque_atual=10, ativo=True,
                           imagem_path=f"uploads/{arquivo}", categoria_id=categorias[categoria_nome].id))
            criados += 1
        db.commit()
        print(f"\nImportação concluída. Produtos novos: {criados}; ignorados: {ignorados}.")
        print("Estoque inicial: 10 unidades por produto para aparecer no PDV.")
        print("Defina os preços no painel antes de vender.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
