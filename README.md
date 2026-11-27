# Skills de arquitetura civil e residencial

Coleção de **25 skills**: as 16 selecionadas inicialmente e 9 complementos pesquisados para arquitetura, interiores, CAD/BIM, ArchViz e pranchas. As justificativas abaixo explicam por que cada uma está aqui.

## Usar com Codex e Claude

- Codex: as skills estão em `.agents/skills/<nome>/SKILL.md`.
- Claude Code: `.claude/skills` é um link para a mesma coleção, evitando cópias divergentes. Em sistemas que não materializam links simbólicos, crie o vínculo localmente ou copie as pastas para `.claude/skills` junto das dependências correspondentes.
- `AGENTS.md` e `CLAUDE.md` delimitam o agente como **arquitetura civil/residencial**. Ter os arquivos não instala Blender, Revit, AutoCAD, bibliotecas Python ou MCPs e não garante acesso a programas no Codex Web.
- Leia cada coluna de requisitos antes de ativar uma skill. A seleção foi inspecionada quanto à origem e estrutura; não houve teste de execução nos programas CAD/BIM/3D nesta sessão.

## Catálogo e justificativas

Estrelas e último push consultados em **26/11/2026**. Estrelas são do repositório inteiro, não de cada skill; não certificam qualidade. O commit em `sources.lock.json` fixa a cópia importada, mesmo se o projeto de origem mudar depois.

| Skill e arquivo completo | Origem · estrelas | Por que foi selecionada | Requisitos e limites |
|---|---|---|---|
| [environmental-analysis](.agents/skills/environmental-analysis/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Analisar clima, sol, ventilação e riscos do terreno antes da implantação. | Exige localização e fontes locais; não substitui levantamento técnico. |
| [occupancy-calculator](.agents/skills/occupancy-calculator/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Conferir a lotação e os dados que alimentam a análise de circulação e saídas. | Original usa IBC/EUA; manter como referência, sem aplicar fatores automaticamente no Brasil. |
| [architecture-knowledge](.agents/skills/architecture-knowledge/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Consultar etapas, entregáveis e vocabulário da prática arquitetônica. | Referência profissional dos EUA; adaptar terminologia ao projeto brasileiro. |
| [site-visit-report](.agents/skills/site-visit-report/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Registrar visitas com evidências, fotos, observações e pendências. | Distinguir o observado do informado e do inferido. |
| [workplan](.agents/skills/workplan/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Organizar etapas e entregas de projetos maiores. | Não altera cronograma contratado sem autorização. |
| [spec-writer](.agents/skills/spec-writer/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Estruturar especificações de materiais e execução. | Original usa CSI/MasterFormat; não é um memorial ABNT pronto. |
| [product-cut-sheet](.agents/skills/product-cut-sheet/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Transformar fontes de um produto numa ficha técnica rastreável. | Depende de PDFs/URLs dos produtos; manter limites das fontes. |
| [ffe-spec-book](.agents/skills/ffe-spec-book/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Reunir mobiliário e acabamentos num caderno de especificações. | Preservar identidade e ordem dos produtos; conferir entregáveis. |
| [slide-deck-generator](.agents/skills/slide-deck-generator/SKILL.md) | [AlpacaLabsLLC/skills-for-architects](https://github.com/AlpacaLabsLLC/skills-for-architects) · 437 ★ | Montar apresentações e pranchas em HTML com organização consistente. | Saída depende das ferramentas disponíveis no agente. |
| [archviz](.agents/skills/archviz/SKILL.md) | [arjun988/blender-skills](https://github.com/arjun988/blender-skills) · 5048 ★ | Planejar visualizações arquitetônicas com escala e câmeras coerentes. | Execução requer Blender e integração compatível. |
| [realistic-style](.agents/skills/realistic-style/SKILL.md) | [arjun988/blender-skills](https://github.com/arjun988/blender-skills) · 5048 ★ | Orientar materiais e detalhes visuais para aparência fotorrealista. | Referência de direção de arte; exige modelagem/render para executar. |
| [lighting](.agents/skills/lighting/SKILL.md) | [arjun988/blender-skills](https://github.com/arjun988/blender-skills) · 5048 ★ | Compor luz natural e artificial nas cenas. | Skill de iluminação de render, não cálculo luminotécnico certificado. |
| [camera-cinematography](.agents/skills/camera-cinematography/SKILL.md) | [arjun988/blender-skills](https://github.com/arjun988/blender-skills) · 5048 ★ | Escolher lentes e enquadramentos sem perder a leitura do edifício. | Manter a câmera da referência quando a tarefa exigir fidelidade. |
| [interior-design-expert](.agents/skills/interior-design-expert/SKILL.md) | [curiositech/some_claude_skills](https://github.com/curiositech/some_claude_skills) · 278 ★ | Apoiar layout, circulação, proporções e decisões de interiores. | Verificar medidas reais e requisitos locais. |
| [color-theory-palette-harmony-expert](.agents/skills/color-theory-palette-harmony-expert/SKILL.md) | [curiositech/some_claude_skills](https://github.com/curiositech/some_claude_skills) · 278 ★ | Selecionar e comparar paletas com critérios perceptivos. | Especialidade original é harmonia cromática de imagens, não especificação técnica de tintas. |
| [canvas-design](.agents/skills/canvas-design/SKILL.md) | [anthropics/skills](https://github.com/anthropics/skills) · 201028 ★ | Diagramar pranchas, painéis e apresentações finais. | Licença Apache-2.0 e licenças OFL das fontes preservadas. |
| [cad-drawings](.agents/skills/cad-drawings/SKILL.md) | [numikel/cad-drawings](https://github.com/numikel/cad-drawings) · 2 ★ | Ler, medir, comparar, editar e plotar desenhos CAD preservando o original. | DXF usa ezdxf; DWG exige conversor ou AutoCAD autorizado, com COM no Windows. |
| [ifc](.agents/skills/ifc/SKILL.md) | [nbharathik/ifc-skills](https://github.com/nbharathik/ifc-skills) · 3 ★ | Consultar propriedades, materiais e quantitativos diretamente do modelo IFC. | Requer IfcOpenShell; identificar método, unidades e elementos sem informação. |
| [cad2bim](.agents/skills/cad2bim/SKILL.md) | [alvin528/CAD2BIM](https://github.com/alvin528/CAD2BIM) · 5 ★ | Reconstruir plantas DXF/PDF/imagens como modelos BIM com evidências. | Requer modelo com visão, Python e IfcOpenShell; validação mecânica não garante fidelidade visual. |
| [ifc-qto-extraction](.agents/skills/ifc-qto-extraction/SKILL.md) | [datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction](https://github.com/datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction) · 447 ★ | Organizar quantitativos do BIM por categoria, nível e tipo para planilhas. | Conversores DDC externos não estão incluídos; conferir unidades e totais antes de uso. |
| [rvt-to-ifc](.agents/skills/rvt-to-ifc/SKILL.md) | [datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction](https://github.com/datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction) · 447 ★ | Descrever um fluxo de conversão de Revit para intercâmbio IFC. | Depende de Windows e RVT2IFCconverter.exe externo; não é conversor nativo embutido. |
| [carbon-calculator](.agents/skills/carbon-calculator/SKILL.md) | [datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction](https://github.com/datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction) · 447 ★ | Comparar o carbono incorporado dos materiais e gerar relatórios. | Fatores de exemplo precisam ser substituídos por dados/EPDs pertinentes ao projeto. |
| [environmental-simulation](.agents/skills/environmental-simulation/SKILL.md) | [Abhinavbwj/Claude-skills-for-Computational-Designers](https://github.com/Abhinavbwj/Claude-skills-for-Computational-Designers) · 238 ★ | Orientar estudos de insolação, luz natural, vento e conforto térmico. | Requer motores como Ladybug/Honeybee/Radiance/EnergyPlus conforme a análise; não presumir que estejam disponíveis. |
| [bim-scripting](.agents/skills/bim-scripting/SKILL.md) | [Abhinavbwj/Claude-skills-for-Computational-Designers](https://github.com/Abhinavbwj/Claude-skills-for-Computational-Designers) · 238 ★ | Automatizar tarefas arquitetônicas no Revit/Dynamo/pyRevit e intercâmbio BIM. | É automação AEC, não arquitetura de software; execução exige o programa e a integração correspondente. |
| [fancy-yard-landscaper](.agents/skills/fancy-yard-landscaper/SKILL.md) | [curiositech/some_claude_skills](https://github.com/curiositech/some_claude_skills) · 278 ★ | Planejar paisagismo residencial articulado com a casa e a manutenção. | Adequar espécies, clima e disponibilidade ao Brasil; não reutilizar recomendações de clima estrangeiro sem revisão. |

## Novas skills por etapa

- **CAD e vetorização/modelagem a partir de plantas:** cad-drawings e cad2bim. Não prometem vetorização exata ou reconhecimento infalível de uma imagem.
- **BIM e quantitativos:** ifc, ifc-qto-extraction, rvt-to-ifc e bim-scripting. Archicad é atendido pela rota IFC, não por uma integração nativa verificada.
- **Conforto e sustentabilidade:** environmental-simulation e carbon-calculator. A skill ambiental é referência de processos de simulação, não um motor de cálculo executado pelo simples carregamento do arquivo.
- **Paisagismo residencial:** fancy-yard-landscaper.

## Referências pesquisadas que não foram copiadas

| Referência | Motivo |
|---|---|
| [SketchUp Render Workflow](https://github.com/boli-bang/sketchup-render-workflow/blob/main/SKILL.md) · 2 ★ | Muito pertinente para exportar cenas e preservar geometria/câmera nos prompts de render. Não foi encontrada licença no repositório; disponível apenas como referência externa. |
| [AutoCAD Skill](https://github.com/ikermoel/autocad-skill/blob/main/SKILL.md) · 10 ★ | Edição DXF focada também em perspectiva; sem licença de redistribuição localizada e sem suporte direto a DWG. |
| [eachlabs architecture-rendering](https://github.com/eachlabs/skills/tree/main/skills/architecture-rendering) · 51 ★ | Requer serviço externo para geração. Não foi localizada licença geral no repositório; não incorporado. |
| [construction-skills](https://github.com/felixkarevo/construction-skills) · 0 ★ | Forte vinculação a normas DACH/alemãs; não selecionado para aplicação direta em residências brasileiras. |
| [DDC energy-simulation](https://github.com/datadrivenconstruction/DDC_Skills_for_AI_Agents_in_Construction/tree/main/5_DDC_Innovative/energy-simulation) | Exemplo usa fallback para clima de Moscou e parâmetros simplificados; não selecionado como simulação residencial confiável sem revisão. |
| [Archify](https://github.com/tt-a1i/archify) | Visualização/diagramas e diagnóstico de arquitetura de software; não integra a coleção civil/residencial. |

## Licenças, origem e dependências

Os conteúdos de terceiros conservam suas licenças. Veja `.agents/licenses/`, a licença dentro de canvas-design e os arquivos OFL das fontes. Não existe uma licença única que substitua as dos projetos originais.

Os caminhos de suporte da Alpaca (`.agents/docs`, `corpus`, `rules`, `schema`, `tools`, partes de `studio` e `skills/project/references`) foram preservados para atender as referências das nove skills importadas. São suporte, não outras skills selecionadas; a coleção não é uma instalação completa do Arch Studio.

Apenas `environmental-simulation` e `bim-scripting` receberam normalização do cabeçalho para incluir `name` e `description`. O corpo integral foi preservado; o cabeçalho de origem está registrado em `sources.lock.json`.

## Brasil e preservação do projeto

As referências IBC/CSI/AIA/LEED e normas estrangeiras dos originais não são automaticamente requisitos brasileiros. Confirmar município, uso, etapa, unidades e regras aplicáveis; diferenciar estudo, premissa e requisito comprovado. Não inferir conformidade legal ou segurança estrutural a partir de um render.

Ao renderizar a partir de plantas/prints: preservar limites do lote, implantação, recuos, aberturas, níveis e enquadramento. Melhorar luz/material não autoriza redesenhar o projeto.
