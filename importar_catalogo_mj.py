"""Importa o catálogo inicial de imagens da M&J Store sem duplicar produtos.
Execute na raiz do projeto: python importar_catalogo_mj.py
Os preços e estoques começam em zero para serem preenchidos pelo administrador.
"""
from pathlib import Path
from sqlalchemy import func
from app.database import SessionLocal
from app.models.categoria import Categoria
from app.models.produto import Produto

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "app" / "static" / "uploads"

# nome do produto, categoria, nome do arquivo
ITENS = [
    ("Camiseta Adidas Preta", "Camisetas", "camisa adidas preta.png"),
    ("Boné Lacoste Azul", "Bonés", "Captura de tela 2026-04-26 114733.jpg"),
    ("Conjunto Adidas Preto", "Camisetas", "Captura de tela 2026-10-14 110641.png"),
    ("Conjunto Adidas Branco", "Camisetas", "Captura de tela 2026-10-14 110834.png"),
    ("Camiseta Adidas Branca", "Camisetas", "Captura de tela 2026-10-14 111323.png"),
    ("Camiseta Jordan Preta", "Camisetas", "Captura de tela 2026-10-14 112227.png"),
    ("Camiseta Jordan Branca", "Camisetas", "Captura de tela 2026-10-14 112258.png"),
    ("Camiseta Jordan Estampada", "Camisetas", "Captura de tela 2026-10-14 112638.png"),
    ("Camiseta Adidas Logo", "Camisetas", "Captura de tela 2026-10-14 131104.png"),
    ("Boné Lacoste Branco", "Bonés", "ChatGPT Image 10 de jun. de 2026, 14_09_18.png"),
    ("Camiseta Nike Preta", "Camisetas", "ChatGPT Image 10 de jun. de 2026, 14_30_42.png"),
    ("Boné Azul", "Bonés", "ChatGPT Image 26 de abr. de 2026, 11_56_46.jpg"),
    ("Jaqueta Adidas Branca", "Jaquetas", "ChatGPT Image 8 de mai. de 2026, 08_41_43.jpg"),
    ("Jaqueta Nike Branca", "Jaquetas", "ChatGPT Image 8 de mai. de 2026, 08_47_20.jpg"),
    ("Jaqueta Nike Preta", "Jaquetas", "ChatGPT Image 8 de mai. de 2026, 08_57_07.jpg"),
    ("Jaqueta Puma Preta e Branca", "Jaquetas", "ChatGPT Image 8 de mai. de 2026, 14_11_23.jpg"),
    ("Jaqueta Esportiva Cinza", "Jaquetas", "ChatGPT Image 8 de mai. de 2026, 14_11_38.jpg"),
    ("Camisa Polo Lacoste Branca", "Camisetas", "ChatGPT Image 8 de mai. de 2026, 14_12_22.jpg"),
    ("Camisa Polo Lacoste Preta", "Camisetas", "ChatGPT Image 8 de mai. de 2026, 14_12_26.jpg"),
    ("Camisa Polo Lacoste Verde", "Camisetas", "ChatGPT Image 8 de mai. de 2026, 14_12_50.jpg"),
    ("Camiseta Puma Preta", "Camisetas", "img_2739-4742f9a1faea391fbe17678194266950-1024-1024.jpg"),
    ("Jaqueta Puma Branca", "Jaquetas", "puma branca.jpg"),
]

def main():
    db = SessionLocal()
    criados = 0
    ignorados = 0
    try:
        categorias = {}
        for nome in ("Camisetas", "Bonés", "Blusa de frio", "Jaquetas"):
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
                ignorados += 1
                continue
            produto = Produto(
                nome=nome,
                preco=0.0,
                estoque_atual=0,
                ativo=True,
                imagem_path=f"uploads/{arquivo}",
                categoria_id=categorias[categoria_nome].id,
            )
            db.add(produto)
            criados += 1
        db.commit()
        print("\nCatálogo M&J Store processado!")
        print(f"Produtos novos: {criados}")
        print(f"Itens já existentes ou sem imagem: {ignorados}")
        print("Categorias garantidas: Camisetas, Bonés, Blusa de frio e Jaquetas")
        print("ATENÇÃO: defina preço e estoque no painel antes de vender.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
