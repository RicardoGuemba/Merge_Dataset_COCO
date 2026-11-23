# Mesclagem e validação de datasets COCO

App desktop para mesclar dois datasets COCO (exportados do Roboflow em `.zip`), com validação e saída compatível com DETR/Roboflow.

**Primeira experiência.** Selecione dois ZIPs COCO exportados do Roboflow. Escolha como conciliar as categorias, processe os arquivos e confira `report.json` junto ao conjunto exportado.

**Arquivos de referência**

- [pyproject.toml](pyproject.toml)
- [tests](tests)

## Recursos

- Seleção de dois `.zip` (formato COCO Roboflow)
- Extração, validação e correções (estrutura, IDs, bbox, disco)
- Estratégias de merge: unir por nome, manter separado, mapeamento manual
- **category_id padrão DETR (0-index)**
- Status de execução (OK/falha) em cada etapa
- Diretório dedicado para ZIPs: `outputs/zips/`
- Persistência dos caminhos da última utilização

## Requisitos

- Python 3.10+
- PySide6
- Pillow

## Instalação

```bash
cd Merge_Dataset_COCO
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Execução

```bash
.venv/bin/python -m src.app.main
```

## Testes

```bash
.venv/bin/python -m pytest tests/ -v
```

## Estrutura esperada (Roboflow)

```
dataset/
├── train/
│   ├── _annotations.coco.json
│   └── *.jpg
├── valid/
│   ├── _annotations.coco.json
│   └── *.jpg
└── test/
    ├── _annotations.coco.json
    └── *.jpg
```

Bbox: COCO `[x_min, y_min, width, height]` em pixels.

## Saída

Todos os arquivos são salvos **abaixo do diretório do projeto** (`Merge_Dataset_COCO/`):

- **Datasets mesclados:** `outputs/merged/` (ou diretório configurado em `outputs/`)
- **ZIPs:** `output_zip/merged_YYYYMMDD_HHMMSS.zip`
- **Relatórios:** `report.json`, `run.log` no diretório de export

## Empacotamento (PyInstaller)

```bash
.venv/bin/pip install pyinstaller
.venv/bin/pyinstaller scripts/build.spec
```
