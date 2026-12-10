CONSULTÓRIO DIGITAL - Dra. Larissa Colaço
=========================================
Cirurgiã-Dentista | CRO-PB 12092 | Olivedos - PB | WhatsApp (83) 99406-9440 | @dralarissacolaco

Sistema web (uma página só) que gera os documentos do consultório em PDF. Roda no navegador,
sem servidor, sem banco de dados e sem login. Publicado pelo GitHub Pages.

Estrutura (mantenha tudo na mesma pasta do repositório)
  index.html            o sistema (HTML, CSS e JavaScript)
  lib/                  jsPDF 2.5.1, pdf-lib 1.17.1 e a fonte Inter (sem depender de site externo)
  docs/                 PDFs-modelo (preenchimento automático e modelos para imprimir)
  logo.png              logo colorida (rose gold)          logo-branca.png   logo para fundo escuro
  logo-horizontal.png   logo colorida na horizontal      marmore.jpg       papel Mármore (fundo branco, veios rosé bem claros)
  marca-dagua.png       símbolo do dente, bem claro      monograma.png     "LC" bem claro (papel Padrão)
  foto.png              foto da Dra. (plano de tratamento, orientações e folder)
  fonte/                scripts que geram a identidade e refazem os PDFs de docs/

Paleta
  Rose gold: rosé principal #B0707A · rosé metálico #BE807D · rosé de destaque #E3B3B0 · rosa-claro #F8EAE8 · papel #FCF5F4 · texto #4A3236

Como publicar no GitHub Pages
1. Settings > Pages. Em "Branch", escolha "main" e a pasta "/ (root)". Salve.
2. Em 1 a 2 minutos o endereço aparece em Settings > Pages.
3. No tablet, abra o endereço e, em Configurações, envie o carimbo e a rubrica (PNG sem fundo).

Privacidade (importante)
- O endereço do GitHub Pages é público, e os PDFs da pasta docs também. São modelos em branco.
- Pacientes, orçamentos, tabela de preços, modelos de prescrição, histórico, CPF da dentista (recibo),
  carimbo e rubrica ficam SOMENTE no navegador do aparelho (localStorage, chave "consultorio_larissa").
  Nunca coloque nada disso no repositório.
- Limpar os dados do navegador apaga tudo: use Configurações > Exportar backup com frequência.
- Cada aparelho tem os seus próprios dados (não há sincronização).

Preenchimento automático
Termo de consentimento, contrato, encaminhamento completo e orientações pós-operatórias saem do PDF
de docs/ já com os dados do paciente. Assinaturas, rubricas e o CPF da dentista ficam em branco.
O prontuário é preenchido à mão (de propósito, não é automático).
O folder de clareamento não tem preço fixo: o valor vem da Tabela de preços (ou dos campos da tela)
e é escrito no PDF na hora de gerar. Em branco, saem linhas para preencher à mão.

Protocolos e medicação
Os textos não trazem protocolo clínico nem doses: a Dra. Larissa usa o protocolo dela e escreve a
medicação na prescrição. No termo de clareamento, o item 1 tem linhas para produto, concentração,
número de sessões e intervalo. Ela não faz implante, então não há termo de implante.

Marca d'água
O dente aparece bem claro ao fundo dos termos de consentimento e do contrato (as folhas com muitas
caixas ficam sem) e é o papel padrão dos
documentos emitidos pelo sistema (pode trocar para Padrão ou Mármore na tela de cada documento).

Para refazer a identidade ou os PDFs de docs/
  python3 fonte/gerar_identidade.py                 # logo, papel, marca d'água, foto provisória
  python3 fonte/refazer_docs.py PASTA_DOS_ORIGINAIS  # aplica a identidade nos PDFs-modelo
Os PDFs de docs/ mantêm o mesmo layout dos originais, então os mapas de coordenadas do index.html
continuam valendo (no termo de consentimento, a página de implante sai e as seguintes sobem uma posição). Se algum PDF mudar de layout, recalcule o mapa e confira visualmente.
O ditado por voz funciona no Chrome e no Edge. Teste cada documento antes de usar com pacientes.
