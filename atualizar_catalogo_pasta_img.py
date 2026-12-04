from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

# Always run relative paths from the project root, even if started elsewhere.
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

STATIC_DIR = ROOT / "app" / "static"
IMG_DIR = STATIC_DIR / "img"
UPLOADS_DIR = STATIC_DIR / "uploads"
IMG_DIR.mkdir(parents=True, exist_ok=True)

# Every picture below belongs to a real product shown in app/static/img.
# The 10 files received separately are also placed in this same img folder.
PRODUCTS = [
    # Existing app/static/img photos (29)
    ("83983d4c5c044cb263254397ecf6abeb-20ccae2f3e452eb56f17653047942186-480-0.webp", "Camisa Puma Branca com Faixas Pretas", "Camisetas", []),
    ("Captura de tela 2026-04-26 114733.jpg", "Boné Lacoste Azul", "Bonés", ["Boné Azul", "Boné Lacoste Azul"]),
    ("Captura de tela 2026-05-08 103628.jpg", "Jaqueta Puma Preta", "Blusa de frio", ["Jaqueta Puma"]),
    ("Captura de tela 2026-05-08 103721.jpg", "Jaqueta Puma Branca", "Blusa de frio", ["Puma Branca"]),
    ("Captura de tela 2026-10-14 110641.png", "Conjunto Adidas Preto e Branco", "Conjuntos", []),
    ("Captura de tela 2026-10-14 110834.png", "Conjunto Adidas Branco e Preto", "Conjuntos", []),
    ("Captura de tela 2026-10-14 111323.png", "Camiseta Adidas Branca", "Camisetas", []),
    ("Captura de tela 2026-10-14 112227.png", "Camiseta Jordan Preta", "Camisetas", []),
    ("Captura de tela 2026-10-14 112258.png", "Camiseta Jordan Branca", "Camisetas", []),
    ("Captura de tela 2026-10-14 112638.png", "Camiseta Jordan Preta Estampada", "Camisetas", []),
    ("Captura de tela 2026-10-14 131104.png", "Camiseta Adidas Preta", "Camisetas", []),
    ("ChatGPT Image 10 de jun. de 2026, 14_02_56.png", "Camiseta Nike Preta Esportiva", "Camisetas", []),
    ("ChatGPT Image 10 de jun. de 2026, 14_09_18.png", "Boné Lacoste Branco", "Bonés", ["Boné Lacoste Branco"]),
    ("ChatGPT Image 10 de jun. de 2026, 14_30_42.png", "Camiseta Nike Preta Dri-FIT", "Camisetas", []),
    ("ChatGPT Image 10 de jun. de 2026, 15_39_15.png", "Camiseta Adidas Preta Performance", "Camisetas", []),
    ("ChatGPT Image 26 de abr. de 2026, 11_56_46.jpg", "Boné Lacoste Preto", "Bonés", []),
    ("ChatGPT Image 8 de mai. de 2026, 08_41_39.jpg", "Jaqueta Adidas Preta", "Blusa de frio", []),
    ("ChatGPT Image 8 de mai. de 2026, 08_41_43.jpg", "Jaqueta Adidas Branca", "Blusa de frio", ["Jaqueta Nike Branca"]),
    ("ChatGPT Image 8 de mai. de 2026, 08_47_20.jpg", "Jaqueta Nike Branca", "Blusa de frio", ["Jaqueta Nike"]),
    ("ChatGPT Image 8 de mai. de 2026, 08_57_07.jpg", "Jaqueta Nike Preta", "Blusa de frio", ["Jaque nike preta", "Jaqueta Nike Preta"]),
    ("ChatGPT Image 8 de mai. de 2026, 09_41_02.jpg", "Camiseta Puma Preta", "Camisetas", []),
    ("ChatGPT Image 8 de mai. de 2026, 14_11_23.jpg", "Jaqueta Adidas Preta e Branca", "Blusa de frio", ["Jaqueta Lacoste", "Jaqueta Lacoste."]),
    ("ChatGPT Image 8 de mai. de 2026, 14_11_38.jpg", "Jaqueta Lacoste Cinza e Azul", "Blusa de frio", []),
    ("ChatGPT Image 8 de mai. de 2026, 14_12_22.jpg", "Camisa Polo Lacoste Branca", "Camisa Lacoste", ["Camisa Lacoste Branca"]),
    ("ChatGPT Image 8 de mai. de 2026, 14_12_26.jpg", "Camisa Polo Lacoste Preta", "Camisa Lacoste", ["Camisa Lacoste Preta"]),
    ("ChatGPT Image 8 de mai. de 2026, 14_12_50.jpg", "Camisa Polo Lacoste Verde", "Camisa Lacoste", ["Camisa Lacoste Verde"]),
    ("WhatsApp Image 2026-10-14 at 11.00.05.jpeg", "Moletom Puma Preto", "Blusa de frio", []),
    ("img_0221-coopb4uqhh.webp", "Camiseta Nike Branca", "Camisetas", []),
    ("img_2739-4742f9a1faea391fbe17678194266950-1024-1024.jpg", "Camisa Polo Puma BMW Preta", "Camisas Polo", []),
    # New photos received separately (10 product images; the second sneaker photo is another angle, not another SKU).
    ("conjunto_adidas_preto.webp", "Conjunto Adidas Preto", "Conjuntos", ["Conjunto Adidas Preto"]),
    ("camiseta_motorsport_azul.webp", "Camiseta BMW Motorsport Azul", "Camisetas", []),
    ("camiseta_puma_preta.webp", "Camiseta Puma Preta com Logo", "Camisetas", []),
    ("camisa_polo_listrada_preta.webp", "Camisa Polo Listrada Preta", "Camisas Polo", []),
    ("camiseta_preta_estampada.webp", "Camiseta Preta Estampada", "Camisetas", []),
    ("camisa_polo_listrada_azul.webp", "Camisa Polo Listrada Azul", "Camisas Polo", []),
    ("tenis_esportivo_preto_branco_1.webp", "Tênis Esportivo Preto e Branco", "Tênis", []),
    ("tenis_nike_preto_branco.webp", "Tênis Nike Preto e Branco", "Tênis", []),
    ("tenis_puma_preto_vermelho.webp", "Tênis Puma Preto e Vermelho", "Tênis", []),
    # An extra black Adidas shirt included in the user-provided uploads collection.
    ("camisa adidas preta.png", "Camiseta Adidas Preta Modelo 2", "Camisetas", ["Camisa Adidas Preta"]),
]

# Not a separate product: alternate angle of the same white/black sports sneaker.
ALTERNATE_ANGLE = "tenis_esportivo_preto_branco_2.webp"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    texto = texto.casefold()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return " ".join(texto.split())


def nome_unico(destino: Path) -> Path:
    if not destino.exists():
        return destino
    base, ext = destino.stem, destino.suffix
    i = 2
    while True:
        candidato = destino.with_name(f"{base}_{i}{ext}")
        if not candidato.exists():
            return candidato
        i += 1


def mesclar_uploads_em_img() -> dict[str, str]:
    """Move all legacy static/uploads images into static/img, removing duplicates by SHA-256."""
    mapping: dict[str, str] = {}
    if not UPLOADS_DIR.exists():
        return mapping
    por_hash: dict[str, Path] = {}
    for p in IMG_DIR.iterdir():
        if p.is_file():
            try:
                por_hash.setdefault(sha256(p), p)
            except OSError:
                pass
    permitidas = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    for origem in sorted(UPLOADS_DIR.iterdir()):
        if not origem.is_file() or origem.suffix.lower() not in permitidas:
            continue
        try:
            digest = sha256(origem)
            destino = por_hash.get(digest)
            if destino is None:
                destino = nome_unico(IMG_DIR / origem.name)
                shutil.move(str(origem), str(destino))
                por_hash[digest] = destino
            else:
                origem.unlink(missing_ok=True)
            mapping[f"uploads/{origem.name}"] = f"img/{destino.name}"
        except OSError as erro:
            print(f"[AVISO] Não foi possível migrar {origem.name}: {erro}")
    # Remove the old folder only if it is now empty.
    try:
        UPLOADS_DIR.rmdir()
    except OSError:
        pass
    return mapping


def main() -> int:
    # Ensure SQLAlchemy sees the actual project database and current models.
    from app.database import SessionLocal, engine
    from app.models.categoria import Categoria
    from app.models.produto import Produto

    # Create a one-time backup of the configured SQLite database before modifying it.
    backup_path = None
    if engine.dialect.name == "sqlite" and engine.url.database and engine.url.database != ":memory:":
        db_file = Path(engine.url.database)
        if not db_file.is_absolute():
            db_file = ROOT / db_file
        if db_file.is_file():
            backup_path = db_file.with_name(db_file.name + ".backup_antes_catalogo_img")
            if not backup_path.exists():
                shutil.copy2(db_file, backup_path)

    db = SessionLocal()
    try:
        moved = mesclar_uploads_em_img()

        # Make product image paths point into the single img folder.
        for produto in db.query(Produto).all():
            caminho_antigo = (produto.imagem_path or "").replace("\\", "/").strip()
            if caminho_antigo.startswith("uploads/"):
                produto.imagem_path = moved.get(caminho_antigo, caminho_antigo.replace("uploads/", "img/", 1))
            elif caminho_antigo and not caminho_antigo.startswith("img/"):
                # Existing records may store only a filename.
                if (IMG_DIR / Path(caminho_antigo).name).exists():
                    produto.imagem_path = f"img/{Path(caminho_antigo).name}"

        db.flush()

        # Resolve all currently registered image hashes to avoid importing the same photo twice.
        hash_para_produto = {}
        nome_para_produtos = {}
        for produto in db.query(Produto).all():
            n = normalizar(produto.nome)
            nome_para_produtos.setdefault(n, []).append(produto)
            if produto.imagem_path:
                rel = produto.imagem_path.replace("\\", "/")
                arquivo = STATIC_DIR / rel
                if arquivo.is_file():
                    try:
                        hash_para_produto.setdefault(sha256(arquivo), produto)
                    except OSError:
                        pass

        categoria_cache = {}
        def categoria_id(nome: str):
            key = normalizar(nome)
            if key in categoria_cache:
                return categoria_cache[key]
            categorias = db.query(Categoria).all()
            cat = next((c for c in categorias if normalizar(c.nome) == key), None)
            if cat is None:
                cat = Categoria(nome=nome, ativo=True)
                db.add(cat)
                db.flush()
            else:
                cat.ativo = True
            categoria_cache[key] = cat.id
            return cat.id

        criados = 0
        atualizados = 0
        ignorados = 0
        faltando = []
        usados = set()

        for arquivo_nome, titulo, nome_categoria, aliases in PRODUCTS:
            arquivo = IMG_DIR / arquivo_nome
            if not arquivo.is_file():
                faltando.append(arquivo_nome)
                continue
            try:
                digest = sha256(arquivo)
            except OSError as erro:
                print(f"[AVISO] Não foi possível ler {arquivo_nome}: {erro}")
                continue
            if digest in usados:
                ignorados += 1
                continue
            usados.add(digest)

            existentes = hash_para_produto.get(digest)
            if existentes is None:
                nomes_procurados = {normalizar(titulo), *(normalizar(a) for a in aliases)}
                for chave in nomes_procurados:
                    lista = nome_para_produtos.get(chave)
                    if lista:
                        existentes = lista[0]
                        break

            cat_id = categoria_id(nome_categoria)
            caminho_relativo = f"img/{arquivo_nome}"
            if existentes is not None:
                if existentes.imagem_path != caminho_relativo:
                    existentes.imagem_path = caminho_relativo
                    atualizados += 1
                if not existentes.ativo:
                    existentes.ativo = True
                hash_para_produto[digest] = existentes
                continue

            produto = Produto(
                nome=titulo,
                preco=0.0,
                estoque_atual=10,
                ativo=True,
                imagem_path=caminho_relativo,
                categoria_id=cat_id,
            )
            db.add(produto)
            db.flush()
            nome_para_produtos.setdefault(normalizar(titulo), []).append(produto)
            hash_para_produto[digest] = produto
            criados += 1

        db.commit()

        total = db.query(Produto).count()
        ativos = db.query(Produto).filter(Produto.ativo == True).count()  # noqa: E712
        com_estoque = db.query(Produto).filter(Produto.ativo == True, Produto.estoque_atual > 0).count()  # noqa: E712
        print("\n========== IMPORTAÇÃO M&J STORE ==========")
        print(f"Fotos antigas movidas para app/static/img: {len(moved)}")
        if backup_path:
            print(f"Backup do banco criado: {backup_path.name}")
        print(f"Novos produtos cadastrados: {criados}")
        print(f"Produtos existentes atualizados com a foto correta: {atualizados}")
        print(f"Fotos já cadastradas/duplicadas ignoradas: {ignorados}")
        print(f"Produtos totais no banco: {total}")
        print(f"Produtos ativos: {ativos}")
        print(f"Produtos ativos com estoque para o PDV: {com_estoque}")
        print("Preços dos novos produtos: R$ 0,00 (defina no painel antes de vender).")
        if faltando:
            print("\n[ATENÇÃO] Estas imagens não estavam na pasta app/static/img:")
            for nome in faltando:
                print(f" - {nome}")
        else:
            print("Todas as fotos previstas foram encontradas.")
        print("==========================================\n")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as erro:
        print(f"\n[ERRO] A importação não foi concluída: {erro}")
        print("Confira se o arquivo .env está na pasta principal e se as dependências estão instaladas.")
        raise
