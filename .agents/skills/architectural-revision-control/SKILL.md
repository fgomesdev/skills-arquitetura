---
name: architectural-revision-control
description: "Manter versões, correções aprovadas e alterações pendentes em projetos e renders. Usar em revisões sucessivas, retorno a uma versão anterior ou quando ajustes antigos reaparecerem errados."
---

# Preservar revisões arquitetônicas

Evitar que uma correção desfaça decisões já aprovadas.

## Procedimento

1. Identificar base indicada, fontes técnicas e estado de aprovação. Não confundir “mais recente” com “aprovada”.
2. Manter registro enxuto no contexto ou em arquivo do projeto autorizado: versão | base | mudanças | invariantes | pendências | aprovação. Não depender de memória entre conversas.
3. Registrar instruções posteriores como substituição somente do requisito afetado. Preservar demais decisões; esclarecer conflitos materiais.
4. Antes de editar, recuperar mudanças acumuladas relevantes. Exemplo: correção de altura não autoriza remover rampa ou mudar pavimentação.
5. Guardar originais e criar nova versão quando houver arquivos. Não sobrescrever ou apagar sem autorização; não afirmar salvamento persistente sem confirmação.
6. Conferir a nova versão contra o pedido atual e a última base aprovada. Tratar resultado gerado como candidato até avaliação e eventual aprovação do usuário; não atribuir aprovação automática.
7. Entregar mudança, preservações verificadas e pendências de forma curta. Em retomada sem registro acessível, declarar lacuna e solicitar apenas o necessário.

## Exemplo

Pedido: “A versão anterior estava certa, só aumente o portão.”
Ação: selecionar a versão anterior identificada, conservar suas demais correções e registrar apenas a alteração do portão.

## Critério de entrega

Versão-base e mudanças são rastreáveis; nenhum estado de aprovação ou arquivo foi inventado.

## Uso combinado

Carregar somente as especialidades necessárias do catálogo do repositório. Reutilizar registros e referências já acessíveis; não carregar todas as skills. Informar brevemente a contribuição efetiva desta skill na entrega, sem alegar execução de ferramentas não utilizadas.
