# Mugen no Frontier EXCEED: Super Robot Taisen OG Saga — Tradução PT-BR (Nintendo DS)

Patch de tradução completa para **Português do Brasil (PT-BR)** de *Mugen no Frontier EXCEED: Super Robot Taisen OG Saga* (Nintendo DS, versão Japan).

> **Download da versão atual:** Baixe o patch `.xdelta` pronto para uso na aba [Releases](https://github.com/thiagocarvalhodemello/mugen-no-frontier-exceed-ptbr/releases/latest).

---

## 📦 Arquivos e Checksums

### ROM Base Necessária (NTSC-J / Japan)
O patch deve ser aplicado sobre uma cópia limpa (não modificada) da ROM japonesa:

- **Arquivo:** `Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds`
- **Tamanho:** `268.435.456` bytes (`256 MiB`)
- **CRC32:** `4770E0EA`
- **MD5:** `DB565B0E6A11E8C87DB15F75FB45D2B3`
- **SHA-1:** `0676CB25B6C33DE63C9C2889DAD213F8653E3A18`
- **SHA-256:** `6E0814EAE09A553B93BDD147F70DC743E562765F78EC4B67DB48FC999B81E8DD`

### Patch (.xdelta)
- **Arquivo:** `Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan) [PT-BR].xdelta`
- **Tamanho:** `618.758` bytes (`~604,3 KiB`)
- **CRC32:** `78A5CDFB`
- **MD5:** `283ECFE64E7959CB68990252BAAE3ABB`
- **SHA-1:** `1E725AA362F718BE6D056DA7C0CA8777457F85DE`
- **SHA-256:** `779D4D79AAAD1B4236ABE6F28D95E998C51D777A321E39A171CEC188C472C0FB`

### ROM Traduzida Resultante (para conferência após aplicar o patch)
- **Tamanho:** `259.959.432` bytes (`~247,9 MiB`)
- **CRC32:** `A0C491F7`
- **MD5:** `7E40FBA6246A7CFBD380FDFF78E9AAF6`
- **SHA-1:** `9A978322BF2443D658AF664306E9AC13156BC0B7`
- **SHA-256:** `69F0B734EC9177C9EB2D92432E86D19D17D2133513EF59D54D36C50692B94FB0`

---

## 🛠️ Como Aplicar o Patch

### Windows / Linux / macOS (Interface Gráfica — Delta Patcher)
1. Baixe o **Delta Patcher** (compatível com patches `.xdelta` / VCDIFF).
2. Em **Original file**, selecione `Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds`.
3. Em **XDelta patch**, selecione `Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan) [PT-BR].xdelta`.
4. Clique em **Apply patch**.

### Linha de Comando (`xdelta3`)
```bash
xdelta3 -d -s "Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds" \
  "Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan) [PT-BR].xdelta" \
  "Mugen no Frontier Exceed - Super Robot Taisen OG Saga (PT-BR).nds"
```

### Android / Navegador
- **Android:** utilize o aplicativo **UniPatcher** (selecione o `.xdelta` como patch e a ROM `(Japan).nds` como origem).
- **Navegador:** utilize o **RomPatcher.js** (suporta arquivos `.xdelta` localmente no navegador).

---

## ✅ Escopo da Tradução

Todo o texto visível ao jogador e os gráficos de menu/HUD em japonês foram traduzidos e adaptados para **Português do Brasil (PT-BR)** (`13.173 / 13.173` strings únicas):

| Categoria | Arquivo(s) no Jogo | Quantidade |
| --- | --- | --- |
| **Scripts de História, Diálogos, Locais e Missões** | `sb/cs/JA/*` + `sb/js/JA/*` (`250` arquivos modificados) | `9.559` strings únicas (`9.514` história + `45` missões / `28.350` ocorrências) |
| **Menus, Sistema, Lojas, Save/Load e Perfis** | `sys/JA/msg.bin` | `248` strings |
| **Itens, Armas, Armaduras, Acessórios e Itens-Chave** | `sys/JA/itemname.bin` | `838` strings (nomes e descrições) |
| **Golpes Normais, Apoios e Supremos** | `battle/dat/JA/*.dat` | `966` strings |
| **Tutoriais / Endlesspedia** | `tuto/JA/*.dat` | `460` strings |
| **Narração de Eventos e Créditos Finais** | `tev/JA/*.tev` (`20` arquivos) | `564` strings (colunas esquerda e direita completas) |
| **Nomes de Inimigos e Chefes** | `sys/JA/enparam.dat` | `219` entradas |
| **Comandos de Espírito (Spirits)** | `sys/JA/spirit.dat` | `136` entradas (nomes `<= 7` bytes + descrições) |
| **Habilidades (Skills)** | `sys/JA/skill.dat` | `120` entradas (nomes e descrições) |
| **Nomes dos Personagens Jogáveis** | `sys/JA/pcparam.dat` | `56` entradas (nomes curtos e completos) |
| **Nomes das Lojas** | `cf/sys/JA/shopdata.pk` | `6` lojas |
| **Fonte Customizada com Acentuação PT-BR** | `sys/kanji.NFTR` | `30` glifos (`á à â ã é ê í ó ô õ ú ü ç Á À Â Ã É Ê Í Ó Ô Õ Ú Ü Ç º ª — …`) |
| **Gráficos de Menu, HUD e Batalha** | `sys/newtitle.pk`, `sys/sysfont.pk`, `battle/sys/mengra.pk` | `3` arquivos gráficos (`NOVO JOGO` / `CARREGAR`, nomes na HUD e abas de batalha) |
| **Banner do Nintendo DS** | Banner interno | Título atualizado + CRC16 recalculado |

---

## ⚙️ Notas Técnicas e de Localização

1. **Fonte Acentuada `11x11` (`sys/kanji.NFTR`):**
   - Os 30 glifos acentuados e sinais do português (`á..…`) foram injetados in-place nos codepoints de 1 byte `0xA6..0xC3` (intervalo de katakana de meia largura não utilizado na tradução), garantindo que cada acento ocupe apenas **1 byte** em buffers binários de tamanho fixo.
2. **Eventos Narrados e Créditos (`tev/JA/*.tev`):**
   - Extraídas e traduzidas ambas as colunas (`col0` e `col1`) de todos os `20` arquivos `.tev` (incluindo introdução, recapitulações entre capítulos e créditos finais).
   - O script de build mede a largura exata em pixels de cada string traduzida na fonte `kanji.NFTR` e ajusta dinamicamente o deslocamento horizontal (`xtile`) para evitar cortes ou quebras na borda direita da tela (`256 px`).
3. **Gráficos de Interface e Batalha (`scripts/patch_graphics.py`):**
   - `sys/newtitle.pk`: botões da tela título traduzidos para `NOVO JOGO` e `CARREGAR` preservando o estilo metálico, contorno e paletas de seleção/inativo.
   - `sys/sysfont.pk`: nomes dos personagens na HUD inferior traduzidos (`ALEDY`, `NEIGE`, `HAKEN`, `KAGUYA`, `ASCHEN`, `SUZUKA`, `REIJI`, `XIAOMU`, `AXEL`, mantendo `KOS-MOS`).
   - `battle/sys/mengra.pk`: todas as `6` abas do menu de batalha (`ESPÍR.`, `GOLPES`, `ITENS`, `STATUS`, `TROCA`, `FUGIR`) e os nomes dos personagens em combate localizados em 4bpp preservando molduras e marcadores.
4. **Scripts `sb/cs` e `sb/js`:**
   - Strings comprimidas com ROR2/ROL2 em blocos de 32 bits são decodificadas, substituídas, recodificadas e têm a tabela de ponteiros/cabeçalho reconstruída automaticamente.
   - Todas as `13.173` strings passam por validação automática sem erros ou avisos de largura (`validate_translations.py --warnings`).
5. **Glossário e Convenções (`work/glossary.md`):**
   - Nomes canônicos, terminologia de combate, mundos e comandos Espírito seguem integralmente o guia em [work/glossary.md](work/glossary.md).

---

## 🔧 Reconstrução a partir do Código-Fonte

Para reproduzir ou modificar a tradução a partir de uma cópia limpa da ROM japonesa (`Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan).nds` na raiz):

```powershell
# Pré-requisitos (Python 3.10+)
pip install ndspy pillow

# 1. (Opcional) Visualizar os 30 glifos PT-BR em work/font_preview.png
python scripts/patch_font.py

# 2. (Opcional) Gerar previews dos gráficos de UI em work/gfx_preview/
python scripts/patch_graphics.py

# 3. Validar todas as traduções (codificação, limites de bytes, tags e largura de linha)
python scripts/validate_translations.py --warnings

# 4. Construir a ROM traduzida em build/
python scripts/build_rom.py
```

*(Caso queira reextrair os textos originais da ROM base para `work/extracted/`, execute `python scripts/extract_all.py`.)*

---

## ⚠️ Aviso Legal

Este repositório distribui **apenas** um patch diferencial (`.xdelta`), ferramentas em Python e arquivos de texto traduzidos — **nenhuma ROM comercial ou material protegido por direitos autorais é distribuído aqui**. É necessário possuir uma cópia legítima da ROM original japonesa (*Mugen no Frontier Exceed - Super Robot Taisen OG Saga (Japan)*) para aplicar o patch.

*Mugen no Frontier EXCEED: Super Robot Taisen OG Saga* é propriedade de **Banpresto / Monolith Soft / Bandai Namco Games**.
