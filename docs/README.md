# Documentação — COCO Dataset Merger

## Fluxo do wizard

1. **Tela 1 — Seleção:** Dataset A, Dataset B (.zip), diretório de trabalho
2. **Tela 2 — Pré-merge:** Extrair, validar, ver problemas, aplicar correções
3. **Tela 3 — Config:** Estratégia de categorias, category_id (DETR/COCO), nomes de imagens
4. **Tela 4 — Merge:** Executar merge, validação pós-merge
5. **Tela 5 — Export:** Salvar dataset, report.json, run.log, ZIP

## Validação

| Severidade | Exemplos |
|------------|----------|
| Erro       | JSON inválido, IDs duplicados, referências órfãs, imagens ausentes |
| Aviso      | BBox fora dos limites, width/height divergente |
| Info       | area ausente, duplicatas entre splits |

## Correções (por risco)

| Risco   | Ações |
|---------|-------|
| Seguro  | Reindex IDs, corrigir width/height do disco, clip bbox, preencher area |
| Médio   | Remover anotações inválidas/órfãs |
| Alto    | Remover imagens ausentes e suas anotações |

Sempre é criado backup `.backup` do JSON antes de aplicar correções.

## Diretórios de saída (sob Merge_Dataset_COCO)

- **outputs/** — datasets mesclados (train/valid/test)
- **output_zip/** — arquivos .zip gerados

## Persistência

Caminhos da última execução são gravados em:
- macOS: `~/Library/Application Support/coco-dataset-merger/last_paths.json`
- Linux: `~/.config/coco-dataset-merger/last_paths.json`
