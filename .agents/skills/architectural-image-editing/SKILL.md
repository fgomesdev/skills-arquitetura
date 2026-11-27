---
name: architectural-image-editing
description: "Preparar e executar edições localizadas de renders, fachadas e interiores preservando regiões aprovadas. Usar ao alterar apenas um elemento, corrigir imagem ou construir um prompt de edição arquitetônica."
---

# Editar imagens arquitetônicas

Reduzir alterações fora do pedido durante edições por imagem.

## Procedimento

1. Confirmar imagem-base acessível e versão indicada. Recuperar correções aprovadas do contexto disponível; perguntar apenas quando a escolha da base mudar o resultado.
2. Separar três listas breves: alterar; preservar; resultado verificável. Identificar região por marcação existente ou descrição inequívoca; não inventar coordenadas precisas.
3. Escrever prompt com fonte, mudança, limites e invariantes: câmera, volumetria, aberturas, níveis, materiais e entorno conforme briefing. Em criação conceitual autorizada, explicitar liberdade de projeto.
4. Usar a ferramenta de edição disponível e incluir as imagens necessárias. Empregar máscara somente se suportada; não prometer bloqueio de pixels ou geometria exata que a ferramenta não ofereça.
5. Comparar saída e base: verificar pedido, alterações colaterais, texto, nitidez e proporção. Se houver regressão importante, não promover a saída como nova base aprovada.
6. Após duas tentativas sem melhoria material, explicar o limite e propor edição manual/modelo 3D ou pedir referência decisiva. Não gerar variações indefinidamente.
7. Se o pedido for apenas um prompt, entregar o prompt; não gerar imagem. Se não houver gerador disponível, informar e entregar instrução utilizável.

## Exemplo

Pedido: “Troque apenas o forro por madeira.”
Prompt: usar a imagem indicada; substituir o acabamento do forro marcado por madeira; manter geometria, iluminação solicitada, mobiliário e câmera; não adicionar elementos.

## Critério de entrega

Mostrar somente artefatos realmente gerados. Relatar divergências relevantes e distinguir revisão visual de garantia dimensional.

## Uso combinado

Carregar somente as especialidades necessárias do catálogo do repositório. Reutilizar registros e referências já acessíveis; não carregar todas as skills. Informar brevemente a contribuição efetiva desta skill na entrega, sem alegar execução de ferramentas não utilizadas.
