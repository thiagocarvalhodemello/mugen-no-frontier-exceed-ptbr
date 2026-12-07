# Glossário Canônico & Guia de Estilo (pt-BR)
**Jogo:** *Mugen no Frontier Exceed: Super Robot Taisen OG Saga* (Nintendo DS)

---

## 1. Regras Técnicas Obrigatórias
1. **Codificação e Caracteres Permitidos:**
   - Use apenas ASCII padrão (`A-Z`, `a-z`, `0-9`, pontuação básica) e os 30 glifos acentuados/pontuação pt-BR suportados pela fonte customizada:
     `á à â ã é ê í ó ô õ ú ü ç Á À Â Ã É Ê Í Ó Ô Õ Ú Ü Ç º ª — …`
   - Símbolos especiais permitidos quando presentes no original: `♪ ★ ☆ ･ × ÷ → ← ↑ ↓`.
   - **NUNCA** deixe caracteres japoneses (hiragana, katakana, kanji) nem aspas japonesas (`「」『』`). Converta diálogos/títulos com aspas japonesas para aspas retas `"` ou omita quando forem apenas marcadores redundantes de título.
   - **NUNCA** use caracteres não mapeados como `ñ`, `¿`, `¡`, `€`, `•`, etc.
2. **Tags de Controle e Placeholders (PRESERVAR EXATAMENTE):**
   - `<n>`: quebra de linha em diálogos e mensagens.
   - `<w>`: pausa aguardando botão (fim de página de diálogo).
   - `<s>`: separador de opções de escolha/menu (SEMPRE preserve a contagem e posição exata de `<s>`).
   - `<c1>`, `<c2>`, `<c7>`, `<cf>`: cores de texto e reset de cor (`<cf>`).
   - `<f8>`, `<f10>`, `<f15>`, `<f30>`, `<f90>`, `<f180>`: pausas de quadro.
   - `%s`, `%d`, `%02d`, `<%s>`: placeholders de formatação — preserve na ordem e quantidade exatas!
   - Em tutoriais (`tuto`) e descrições de técnicas/habilidades (`skill`, `battle_dat`), quebre linhas com `\n` (não `<n>` se o original usar `\n`; respeite o separador do original).
3. **Limites de Tamanho:**
   - **Buffer fixo (`max_bytes`):** Cada caractere ASCII ou pt-BR acentuado ocupa **1 byte** (`♪`, `★`, `☆`, `×`, `÷` ocupam 2 bytes). Se `max_bytes` for um número (ex.: `7`, `17`, `31`, `41`), `len(encode_ptbr(texto)) <= max_bytes` é **ESTRITO E INVIOLÁVEL**. Abrevie com clareza se necessário, sem cortar palavras de forma feia.
   - **Largura de linha (`max_line_chars`):**
     - Diálogos (`sb_cs`, `sb_js`) e tutoriais (`tuto`): máximo **38 caracteres visíveis por linha** (descontando tags `<...>`), usando `<n>` (ou `\n` em tutoriais) entre linhas.
     - Para páginas de diálogo com `<w>`, tente manter no máximo **3 linhas por página `<w>`**. Se uma fala longa precisar de mais de 3 linhas, divida naturalmente em páginas com `<w>` apenas se o original tiver falas muito longas, ou mantenha dentro de 3–4 linhas concisas. (Em falas curtas de 1–3 linhas, mantenha exatamente o mesmo número de `<w>`).
     - Em descrições de menu estreitas (`msg.bin` `sub_042..sub_051`), mantenha linhas curtas (**<= 24 caracteres**).

---

## 2. Personagens Principais, Aliados e Vilões (`pcparam` & História)
| Japonês | Nome Curto (`<=17B`) | Nome Completo (`<=34B`) | Notas / Tom de Voz |
|---|---|---|---|
| アレディ / アレディ･ナアシュ | Aledy | Aledy Naash | Protagonista. Guerreiro jovem, honrado, formal e educado ("senhor/senhora", "mestre"). |
| ネージュ / ネージュ･ハウゼン | Neige | Neige Hausen | Princesa fada. Altiva, refinada, às vezes sarcástica ou impaciente, mas bondosa. |
| ハーケン / ハーケン･ブロウニング | Haken | Haken Browning | Caçador de recompensas. Irônico, confiante, descontraído, fala como cowboy/malandro esperto. |
| 神夜 / 楠舞 神夜 | Kaguya | Kaguya Nanbu | Princesa ingênua e polida. Bordaão "~ao extremo" / "~demais da conta" (para `～極まりないです` use "~ao extremo!"). |
| アシェン / アシェン･ブレイデル | Aschen | Aschen Bradel | Androide séria, lógica e sarcástica ("Code: Lamia"). |
| 錫華 / 錫華姫 | Suzuka | Princesa Suzuka | Princesa oni/shikigami, orgulhosa e arcaica ("vós", "pois bem", tom nobre). |
| 零児 / 有栖 零児 | Reiji | Reiji Arisu | Agente da Shinra, sério e rápido nas réplicas secas ao lado de Xiaomu. |
| 小牟 | Xiaomu | Xiaomu | Espírito-raposa de 765 anos, brincalhona, cheia de referências pop e piadas. |
| ＫＯＳ－ＭＯＳ | KOS-MOS | KOS-MOS | Androide de combate, fala técnica, objetiva e sem emoção. |
| アクセル / アクセル･アルマー | Axel | Axel Almar | Amnésico animado, otimista e fanfarrão; bordão "Mas olha só..." / "Pois é!". |
| アルフィミィ | Alfimi | Alfimi | Misteriosa, fala gentil, poética e um pouco sombria ("~não é?"). |
| アルクオン | Arcuon | Arcuon | Mecânico/ser especial; manter Arcuon. |
| フェイクライド | Feikraide | Feikraide | Robô/mecha aliado/rival (ou Fake Ride -> **Feikraide**). |
| ファントム | Phantom | Phantom | Mecha Phantom. |
| ナハト / アルトアイゼン･ナハト | Nacht | Alteisen Nacht | Mecha Alteisen Nacht. |
| アーベント / ヴァイスリッター･アーベント | Abend | Weissritter Abend | Mecha Weissritter Abend. |
| アークゲイン | ArcGain | ArcGain | Mecha ArcGain. |
| ファイターロア / ファイター･ロア | Fighter Roar | Fighter Roar | Herói mascarado. |
| Ｍ.Ｏ.Ｍ.Ｏ. | M.O.M.O. | M.O.M.O. | Androide gentil e educada. |
| Ｔ－ｅｌｏｓ | T-elos | T-elos | Fria, arrogante e implacável. |
| 沙夜 | Saya | Saya | Antagonista sedutora e calculista. |
| エイゼル / エイゼル･グラナータ | Ezel | Ezel Granata | Vilão / rival. |
| カッツェ / カッツェ･コトルノス | Katze | Katze Kotolnos | Comerciante/informante excêntrico e dramático. |
| ヘンネ / ヘンネ･ヴァルキュリア | Henne | Henne Valkyria | Fala firme e militar/protetora. |
| キュオン / キュオン･フーリオン | Kyon | Kyon Feulion | Jovem energética. |
| 琥魔 | Koma | Koma | Vendedora/aliada educada e comercial. |
| ドロシー / ドロシー･ミストラル | Dorothy | Dorothy Mistral | Mecânica/aliada gentil. |
| アン / アン･シレーナ | Anne | Anne Sirena | Capitã pirata enérgica e amigável. |
| マークハンター | Mark Hunter | Mark Hunter | |
| ヴァナー / ヘラ / ジョーム | Vana / Hera / Jorm | — | Os Três Irmãos Gand (`ガンド三兄弟` = Três Irmãos Gand). |
| ロック / ロック･アイ | Lock / Lock Eye | Lock Eye | Líder dos Shura inimigos. |
| ゲルダ / ヘイムレン | Gerda / Heimlen | — | "Gerda do Espelho Gélido" (`凍鏡のゲルダ`), "Heimlen do Som" (`操音のヘイムレン`). |
| ガグン / リグ | Gagun / Rig | — | Gagun-Rauz (`ガグン･ラウズ`), Rig (`リグ`). |
| 剛龍鬼 / 剛鬼 | Goryuki / Gouki | — | Mestre de Aledy (`師匠` = Mestre). |
| 鞠音 | Marion | Marion | Amiga/personagem da nave Neverland. |
| ピート / クレート | Pete / Crate | — | |

---

## 3. Mundos, Locais e Organizações
- **エンドレス・フロンティア** → **Fronteira Infinita** (ou *Endless Frontier* em subtítulos; no texto corrido: **Fronteira Infinita**).
- **クロスゲート** → **Portão Cruzado**
- **波国 (なみのくに)** → **Hakoku** (ou *País das Ondas / Hakoku*; preferir **Hakoku**).
- **修羅 (シュラ)** → **Shura**
- **ロストエレンシア** → **Lost Herencia** (e **新ロストエレンシア** → **Nova Lost Herencia**)
- **神楽天原 (かぐらあまはら)** → **Kagura Amahara**
- **エルフェテイル** → **Elfetale** (e **メギ・エルフェテイル** → **Megi-Elfetale**)
- **デューネポリス** → **Dunepolis**
- **フォルミッドヘイム / 新フォルミッドヘイム** → **Formido Heim** / **Nova Formido Heim**
- **ヴァルナ・ストリート** → **Rua Varuna**
- **アグラッドヘイム** → **Agrad Heim**
- **アイスベルク監獄** → **Prisão Iceberg**
- **ミラビリス城 / 武酉城 / エスピナ城 / 滅魏城 / アブリエータ城** → **Castelo Mirabilis / Castelo Taketori / Castelo Espina / Castelo Megi / Castelo Abrieta**
- **エスメラルダ城塞** → **Fortaleza Esmeralda**
- **覇龍の塔 / オリトリア北塔 / バレリアネア塔** → **Torre Haryu / Torre Norte Oritoria / Torre Valerianea**
- **不死桜** → **Cerejeira Imortal**
- **ドゥルセウス封墓** → **Tumba Selada Dulceus**
- **龍寓島** → **Ilha Ryugu**
- **シュラーフェン・セレスト** → **Schlafen Celeste**
- **シュテルベン・シュロス** → **Sterben Schloss**
- **ツァイト・クロコディール** → **Zeit Krokodil**
- **サイレント・ウォークス号** → **Silent Walks**
- **ジャイアント・マーカス号** → **Giant Marcus**
- **マイティエーラ** → **Mighty Ella**
- **ネバーランド** → **Neverland**
- **森羅** → **Shinra**
- **ヴェクター･インダストリー** → **Vector Industries**

---

## 4. Termos de Sistema, Batalha e Menus
- **通常技 / 援護技 / 特殊技 / 必殺技 / 合体技** → **Golpe Normal / Golpe de Apoio / Técnica Especial / Golpe Supremo / Golpe Combinado**
- **精神コマンド** → **Comandos Espírito** (ou **Espírito** em menus curtos)
- **特殊技能** → **Habilidades**
- **隊列 (FRONT / BACK)** → **Formação (FRONT / BACK)** (frente / retaguarda)
- **支援キャラ / 支援効果** → **Personagem de Apoio / Efeito de Apoio**
- **模擬戦** → **Simulação** (ou **Batalha Simulada**)
- **賞金首 / 手配書** → **Procurado / Cartaz de Procura**
- **武装 / 防具 / アクセサリ / 消費アイテム / 貴重品** → **Armas / Armaduras / Acessórios / Consumíveis / Itens-Chave**
- **威力 / ゲージ上昇 / 追加効果 / BLOCK貫通 / 気絶効果** → **Poder / Carga / Efeito / Quebra BLOCK / Atordoar**
- **状態異常** → **Status Anormal** (ou **Alterações de Status**)
- **交代** → **Troca**
- **防御 / 逃走** → **Defender / Fugir**
- **はい / いいえ** → **Sim / Não**
- **取引所 / 万屋 / 秘店 / 菓子店 / 出張商店** → **Mercadão / Empório / Loja Secreta / Confeitaria / Loja Móvel**
  - `取引所『ナイスガイズ』` → `Mercadão "Nice Guys"`
  - `万屋『大判小判』` → `Empório "Oban Koban"`
  - `秘店『特別ですわよ？』` → `Loja Secreta "Especial, viu?"`
  - `取引所『プリンス･キラー』` → `Mercadão "Prince Killer"`
  - `菓子店『ファッティ･ヘンゼル』` → `Doces "Fatty Hansel"`
  - `出張商店『猫騒堂』` → `Loja Móvel "Nekosodo"`

---

## 5. Comandos Espírito (`spirit.dat` — LIMITE ESTRITO DE 7 BYTES!)
Cada nome de Espírito tem espaço máximo de **7 bytes** (7 caracteres). Sugestões canônicas `<= 7` chars:
- 根性 → `Vigor` (5) | ド根性 → `Vigor+` (6) | 信頼 → `Confia` (6) | 友情 → `Amizade` (7) | 絆 → `Laço` (4) | 愛 → `Amor` (4)
- 復活 → `Reviver` (7) | 期待 → `Esperar` (7) | 八卦 → `Presság` (7) / `Oráculo` (7) | 気合 → `Fôlego` (6) | 気迫 → `Ímpeto` (6) | 激励 → `Ânimo` (5)
- 鼓舞 → `Brado` (5) | 補給 → `Suprir` (6) | 祈り → `Prece` (5) | 舞踊 → `Dança` (5) | 脱力 → `Exaust` (6) | 言霊 → `Mantra` (6)
- 廃止 → `Anular` (6) | 足かせ → `Travar` (6) | 撹乱 → `Perturb` (7) | 毒舌 → `Veneno` (6) | 狙撃 → `Mira` (4) | 闘気 → `Aura` (4)
- 覚醒 → `Despert` (7) | 孤高 → `Solitár` (7) | 鉄壁 → `Muralha` (7) | 加速 → `Acelera` (7) | 集中 → `Foco` (4) | 闘志 → `Garra` (5)
- 士気 → `Moral` (5) | 信念 → `Crença` (6) | 結界 → `Barreira` -> `Escudo` (6) | 高揚 → `Euforia` (7) | 博打 → `Aposta` (6) | 式占 → `Rito` (4)
- 努力 → `Esforço` (7) | 応援 → `Apoio` (5) | 幸運 → `Sorte` (5) | 手加減 → `Piedade` (7) | 不屈 → `Tenaz` (5) | 閃き → `Reflexo` (7)
- 突撃 → `Avanço` (6) | 直撃 → `Direto` (6) | 必中 → `Certeir` (7) | 感応 → `Sintoni` (7) | 情熱 → `Paixão` (6) | 電瞬 → `Relâmp` (6)
- 熱血 → `Fervor` (6) | 魂 → `Alma` (4) | 切り札 → `Trunfo` (6) | 奇跡 → `Milagre` (7) | 覇気 → `Supremo` (7) | 連携 → `Combo` (5)
- 号令 → `Ordem` (5) | 見切り → `Esquiva` (7) | 両断 → `Cortar` (6) | 修練 → `Treino` (6) | 奇襲 → `Embosc` (6) | ド迫力 → `Impacto` (7)
- 混乱 → `Confus` (6) | 恐怖 → `Terror` (6) | 軽身 → `Leveza` (6) | 重身 → `Peso` (4) | ボツ → `Nulo` (4) | 再動 → `Reagir` (6)
- 回復 → `Curar` (5) | 戦慄 → `Pavor` (5)
