"""Relatório da coleta v3. Revise a discussão antes de aplicá-la a novos dados."""
import json, sys, io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_report_docx import *
from PIL import Image,ImageDraw,ImageFont
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml.ns import qn
from decimal import Decimal, ROUND_HALF_UP
def load(file):return json.loads(Path(file).read_text(encoding='utf8'))
run=REPO_ROOT / 'runs/v2'
M=load(run/'manifest.json')
S=M['stories']
raw=load(run/'results_raw.json')
raw+=load(REPO_ROOT/'runs/v3/results_raw.json')
metrics=load(REPO_ROOT/'runs/v3/metrics.json')
labels=dict(A='baseline',B='simple',C='augmented',D='examples')
letters='ABCD'
names=['Sem regras','Regras simples','Bidirecionais','Com exemplos']
X={(e['story_id'],l):e for e in raw for l,v in labels.items() if e['condition']==v}
def pred(s,c):return X[s['id'],c]['parsed']
def ok(s,c):return pred(s,c)['status']==s['ground_truth']['status']
def n(x):return f'{x:,}'.replace(',','.')
def f(x,k=1):return str(Decimal(str(x)).quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_UP)).replace('.',',')
def pct(x,y):return f(100*x/y)+'%'
def frac(x,y):return f'{x}/{y}  ({pct(x,y)})'
def acc(k,key):return frac(k[key]['correct'],k[key]['total'])
def group(cat):return [s for s in S if s['categoria']==cat]
cats=[('valida','Válidas'),('omissao','Omissões'),('contradicao','Contradições de domínio'),('estrutural_ufo','Restrições estruturais UFO')]
assert len(X)==len(raw)==96 and all(e['schema_ok'] for e in raw)
for c,d in metrics.items():
 assert sum(ok(s,c) for s in S)==d['status_accuracy']['correct']
 assert sum(e['tokens']['total'] for e in raw if e['condition']==labels[c])==d['tokens']['total']
if counts_check := [metrics[k]['status_accuracy']['correct'] for k in letters]:
 if counts_check != [14,17,17,18]:
  raise ValueError("A coleta mudou. Revise as interpretações antes de gerar o relatório.")
doc=Document(OUT_DOCX)
old=[p.text for p in doc.paragraphs]
for el in list(doc._element.body)[4:]:
 if el.tag!=qn('w:sectPr'):doc._element.body.remove(el)
for rel in list(doc.part.rels.values()):
 if rel.reltype.endswith('/image'):doc.part.drop_rel(rel.rId)
for r in doc.paragraphs[3].runs:
 if 'Versão revisada' in r.text:r.text=r.text.replace('Versão revisada (DOCX)','Estudo comparativo de quatro condições')
def h(t,l=1,new=False):
 p=add_styled_heading(doc,t,l)
 p.style=f'Heading {l}'
 p.paragraph_format.page_break_before=new
 if new:p.paragraph_format.space_before=Pt(0)
def page(t):h(t,new=True)
def sub(t):h(t,2)
def b(t):return add_body(doc,t,space_after=6,align=Align.LEFT)
def table(title,cols,rows,widths,size=9.5):
 if title:add_table_caption(doc,title)
 t=add_styled_table(doc,cols,rows,widths,font_size=size)
 for col,w in zip(t.columns,widths):col.width=Cm(w)

def counts(ss):return [sum(ok(s,l) for s in ss) for l in letters]
def cases(a,b):
 return [s['id'] for s in S if not ok(s,a) and ok(s,b)]
def display(ids):
 return ', '.join(i[3:] for i in ids) or '—'
def scores(l):
 d=metrics[l]
 tp,fn,fp,tn=[d['confusion_matrix'][k] for k in ['violacao/violacao','violacao/valido','valido/violacao','valido/valido']]
 assert (tp+fn,fp+tn)==(16,8)
 return [tp,fn,fp,tn]
cs=counts(S)
tok=[metrics[l]['tokens']['total'] for l in letters]
def q(x):return f'{100*x+1e-9:.1f}'.replace('.',',')+'%'
ba=[(tp/16+tn/8)/2 for tp,fn,fp,tn in map(scores,letters)]
def chart():
 im=Image.new('RGB',(1600,547),'white')
 draw=ImageDraw.Draw(im)
 def txt(x,y,t,sz=34,bold=False,color='#1B365D'):
  draw.text((x,y),t,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/calibri'+('b' if bold else '')+'.ttf',sz),anchor='lm')
 colors=['#1D567A','#067965']
 for j,lab in enumerate(['Violações detectadas','Histórias válidas aceitas']):
  x=379+j*585
  draw.rectangle((x,15,x+42,45),fill=colors[j]);txt(x+62,29,lab,35,True)
 for i,l in enumerate(letters):
  tp,fn,fp,tn=scores(l); y=83+118*i
  txt(4,y+38,l+'   '+names[i],34,True)
  for j,(v,num) in enumerate([(tp,16),(tn,8)]):
   yy=y+42*j
   draw.rectangle((380,yy,1420,yy+30),fill='#EDF1F5')
   if v:draw.rectangle((380,yy,380+1040*v/num,yy+30),fill=colors[j])
   txt(1443,yy+15,f'{v}/{num}',34,True,colors[j])
 out=io.BytesIO();im.save(out,format='PNG');out.seek(0)
 p=doc.add_paragraph();p.alignment=Align.CENTER;p.paragraph_format.keep_with_next=True
 pic=p.add_run().add_picture(out,width=Cm(15.6))
 pic._inline.docPr.set('descr','Proporções de violações detectadas e histórias válidas aceitas, detalhadas na tabela 5.')
 p=add_table_caption(doc,'Figura 1. A barra azul representa a sensibilidade e a verde, a especificidade. O comprimento indica a proporção de acertos dentro de cada classe.')
 p.paragraph_format.keep_with_next=False

title='Ontologias no apoio a LLMs para análise de requisitos de sistemas'
doc.paragraphs[2].runs[0].text=title.replace(' para análise','\npara análise')
doc.sections[0].header.paragraphs[0].runs[0].text='Engenharia de Ontologias   /   Análise de requisitos com LLMs     •     UFRJ, IC   2026.2'
sub('Resumo')
b('Investigamos em que condições o uso de ontologias melhora a análise de requisitos de sistemas por grandes modelos de linguagem (LLMs). Construímos um auditor em Python que traduz restrições do ReqON em instruções para o Gemini. Após duas implementações, comparamos quatro condições nas mesmas 24 histórias. Sem regras, o modelo detectou 7 das 16 violações. Com regras simples ou bidirecionais, detectou as 16, mas rejeitou sete das oito histórias válidas. Ao acrescentar exemplos de outro domínio, detectou 14 violações e reduziu os falsos positivos para quatro. Os resultados mostram por que a avaliação de um auditor deve considerar tanto os problemas encontrados quanto as revisões desnecessárias que ele solicita.')
b('Palavras-chave — Engenharia de requisitos, OntoUML, UFO, ReqON, modelos de linguagem.')
h('1 Introdução')
b('Uma equipe descreve um requisito de emissão de recibos e registra que o cliente revisou sua especificação. Isso permite concluir que o requisito foi levantado com esse cliente? O interesse pelo artefato e a origem do requisito são relações diferentes. Uma LLM pode produzir uma explicação plausível e, ainda assim, aceitar como completa uma história que só informa uma delas.')
b('A proposta de trabalho final [5] escolheu a alternativa 3 da disciplina, dedicada ao uso de ontologias para melhorar aplicações de LLMs em Engenharia de Software. Nosso recorte é a auditoria de requisitos escritos em linguagem natural. Estudamos se tornar explícitas as regras do domínio ajuda o modelo a encontrar omissões e contradições e a fundamentar os alertas que produz.')
sub('1.1 Pergunta de pesquisa')
b('Em que medida fornecer restrições ontológicas a uma LLM melhora sua capacidade de distinguir requisitos incompletos ou contraditórios de descrições válidas? Para responder, observamos quais violações o modelo encontra, quantas histórias válidas ele rejeita, que regra indica e quantos tokens consome.')
page('1.2 Da proposta original ao estudo realizado')
sub('O auditor previsto na proposta')
b('O plano inicial previa escrever um modelo OntoUML em TONTO, exportá-lo para OWL/gUFO e usar a biblioteca RDFLib em Python para ler o grafo. O programa extrairia restrições de multiplicidade e as incluiria dinamicamente no prompt. O usuário apresentaria uma proposição ou pergunta e receberia uma avaliação de conformidade com o modelo [5].')
b('A comparação entre respostas com e sem contexto ontológico já fazia parte do plano. Pretendíamos verificar omissões de participantes obrigatórios e contradições de multiplicidade, além de comparar consumo de tokens, precisão e possíveis alucinações. A escolha do domínio ficou em aberto na proposta.')
sub('Por que reutilizamos uma ontologia de requisitos')
b('Escolhemos o ReqON [1, 3] por distinguir requisitos, artefatos, documentos e pessoas envolvidas na elicitação. Essas distinções permitem testar, por exemplo, se o modelo percebe a diferença entre obter um requisito de uma pessoa e registrar que ela tem interesse no artefato que o descreve. A reutilização concentrou o trabalho na auditoria e forneceu um modelo de referência comum às duas implementações.')
sub('Por que lemos o JSON do OntoUML')
b('O arquivo do catálogo já contém identificadores de classes, extremidades de associações, multiplicidades e conjuntos de generalização. A leitura direta permitiu rastrear essas informações até o modelo de origem sem introduzir uma conversão adicional. O arquivo Turtle do catálogo descreve o modelo no vocabulário OntoUML. Não o tratamos como uma exportação OWL/gUFO com axiomas de domínio.')
b('Essa decisão tem um custo. Não entregamos o código-fonte TONTO nem implementamos a extração via RDFLib. Assim, respondemos apenas em parte à primeira questão de competência. Também foi necessário recuperar manualmente os estereótipos ausentes da serialização.')
sub('Por que separamos o diálogo do teste em lote')
b('Uma conversa permite pedir explicações e testar reparos, mas uma pergunta anterior pode influenciar a próxima resposta. Para comparar as condições, usamos consultas isoladas com histórias e gabaritos fixos. A segunda implementação manteve o diálogo em um programa separado. As respostas interativas servem à exploração qualitativa e ficam fora das métricas.')
b('A avaliação quantitativa cobre vereditos, tipos de erro, identificadores e consumo. Uma classificação correta pode vir acompanhada de uma explicação inventada. Por isso, tratamos os exemplos de afirmações sem suporte como evidências qualitativas. A taxa de alucinações prevista na proposta permanece em aberto.')
page('2 Fundamentos e recorte da ontologia')
b('Reutilizamos a versão de 2018 do ReqON disponível no catálogo OntoUML/UFO [3]. Um requisito representa o conteúdo que se deseja estabelecer. Um artefato registra esse conteúdo e um documento reúne artefatos. Misturar esses níveis altera o significado das restrições de quantidade e de classificação.')
sub('2.1 Multiplicidades e direção das relações')
b('O extrator identificou 41 relações binárias nos pacotes selecionados. Para cinco delas, escolhemos os verbos e os identificadores das relações e geramos as expressões de quantidade a partir das duas extremidades no arquivo ontology.json. A multiplicidade na extremidade de destino informa quantas instâncias podem estar vinculadas a cada instância da origem.')
table('Tabela 1. Regras de domínio utilizadas na auditoria',['Regra','Relação ou partição','Critério aplicado'],[
['R1','Responsabilidade','Cada documento exige ao menos um engenheiro. Um engenheiro pode responder por zero ou mais documentos.'],
['R2','Origem','Cada requisito deve ter ao menos uma parte interessada como fonte. O modelo marca essa relação como derivada.'],
['R3','Estrutura das partes','Todo artefato é simples ou composto, de forma exclusiva. O artefato de requisito é simples e o documento de requisitos é composto.'],
['R4','Descrição','Cada artefato de requisito descreve exatamente um requisito. Um requisito pode ser descrito por vários artefatos.'],
['R5','Interesse','Cada parte interessada demonstra interesse em ao menos um artefato de requisito. Cada artefato exige ao menos um interessado.'],
['R6','Pertencimento','Um documento contém um ou mais artefatos de requisito. Cada um pertence a zero ou um documento.'],
['R8','Natureza','Um artefato pode ser no máximo um entre item de informação, item de software e documento. Outras naturezas são admitidas.']
],[1.45,4.05,10.5])
sub('2.2 Disjunção e cobertura')
b('R3 e R8 separam classes mutuamente exclusivas [4]. Só R3 exige que todo artefato esteja em uma das subclasses listadas. Assim, um artefato simples que não pertence a nenhuma das três classes de natureza é permitido em US-22. Já US-10 admite dois diagnósticos, pois classifica a mesma entidade como artefato de requisito e documento de requisitos, classes disjuntas pelos dois caminhos de herança.')
b('O limite de um documento por artefato decorre do valor 0..1 de R6. A agregação compartilhada, isoladamente, não impõe esse limite. A relação geral que exige ao menos dois componentes em um artefato composto está fora do recorte. Uma decisão de validade vale apenas para as regras selecionadas.')
page('3 Método experimental')
sub('3.1 Regras de modelagem e procedência')
b('As 57 classes da serialização consultada não trazem estereótipos preenchidos. Para 16 classes de referência, usamos o mapeamento manual mantido com o projeto a partir de Duarte et al. [1]. O código confere nomes e identificadores. A interpretação dos estereótipos continua sujeita a revisão conceitual.')
table('Tabela 2. Metarregras de UFO formalizadas manualmente para o recorte',['ID','Propriedade','Interpretação operacional'],[
['R7a','Identidade','Um kind não pode especializar outro kind.'],
['R7b','Provedor de identidade','Um subkind deve herdar um único princípio de identidade dos provedores admitidos no recorte.'],
['R7c','Rigidez','Um tipo rígido não pode especializar um tipo anti-rígido, como um papel ou uma fase.'],
['R7d','Dependência relacional','O exercício de um papel depende de uma condição relacional. A anti-rigidez indica que o indivíduo pode deixar de exercer o papel.'],
['R7e','Disjunção','Uma instância não pode ocupar duas subclasses do mesmo conjunto disjunto. R3 e R8 aplicam esse padrão.']
],[1.5,4.3,10.2])
sub('3.2 Histórias e gabarito')
b('Construímos 24 casos sintéticos. Dezenove descrevem indivíduos e cinco tratam de tipos e hierarquias. O conjunto inclui oito histórias válidas e dezesseis violações. Entre as violações, há cinco omissões e onze contradições, das quais cinco testam metarregras de UFO. Os grupos misturam casos simples de vocabulário controlado e paráfrases em português.')
b('Uma omissão ocorre quando a descrição de um vínculo deixa de informar um participante obrigatório. Uma negação explícita de uma obrigação constitui contradição. Em US-08, o texto não informa o conteúdo do documento. Em US-20, afirma que o artefato não descreve requisito algum. A primeira história está incompleta e a segunda contradiz R4.')
sub('3.3 Política de auditoria')
b('Para descrições de vínculos, exigimos a menção dos participantes obrigatórios. Nas frases que tratam apenas de classificação ou hierarquia, o modelo deve avaliar a proposição apresentada. Uma classe ausente no campo de diagnóstico pode representar um vínculo que falta, ainda que a pessoa já apareça na história com outra função.')
b('Os prompts dão prioridade a contradições explícitas sobre omissões. A avaliação considera o campo estruturado da resposta. Uma justificativa que contradiz esse campo entra na análise qualitativa, sem alterar a pontuação. Para US-10, aceitamos R3 ou R8. Para US-17, aceitamos a regra específica R3 ou a metarregra R7e.')
page('4 Como o pipeline de auditoria evoluiu')
sub('4.1 Primeira implementação na branch main')
b('Na primeira versão, o extrator em Python percorreu os pacotes do ReqON, resolveu os identificadores das classes e catalogou 33 relações. Para cinco relações de interesse, o programa associou o identificador a uma frase preparada pelos autores. As frases e as expressões formais estavam fixadas no código. O extrator também leu os conjuntos de generalização e incorporou as cinco metarregras de UFO.')
b('O programa reuniu as 12 regras em um bloco de texto. Para cada uma das 15 histórias, montou dois prompts. O primeiro solicitava uma avaliação pelo conhecimento geral do modelo. O segundo incluía o bloco e exemplos de respostas. O script enviou 30 consultas ao Gemini, interpretou o JSON e salvou o texto da resposta, o status, o tipo de erro, a regra indicada, a entidade ausente, a justificativa e o consumo de tokens.')
sub('O que a primeira rodada demonstrou')
b('Os acertos passaram de 7 para 15 com o acréscimo do contexto. O consumo passou de 7.755 para 25.418 tokens, ou 3,28 vezes o volume sem regras. A primeira versão demonstrou que o modelo conseguia aplicar critérios explícitos e indicar as regras usadas. A formulação curta também facilitava a revisão das frases pelos autores.')
b('Dois fatores limitam a interpretação dos 15 acertos. O exemplo de R4 usava os identificadores RQ-09a e RQ-09b da própria US-09. Os exemplos de R7a e R7c antecipavam as hierarquias testadas em US-13 e US-14. Além disso, a frase enviada à LLM podia permanecer inalterada mesmo quando a multiplicidade do modelo mudava.')
sub('4.2 Segunda implementação na branch dev/giulia')
b('A revisão incluiu o pacote GORO, ampliou o catálogo para 41 relações e passou a distinguir relações derivadas e agregações. O conjunto de 15 histórias foi ampliado primeiro para 19 e depois para 24. Acrescentamos casos em que uma regra permite uma situação aparentemente incomum, como um artefato que não pertence a documento algum.')
b('Mantivemos a escolha manual das cinco relações e dos verbos. O programa passou a ler os limites das duas extremidades e a gerar as expressões de quantidade. Em um teste local, alteramos o mínimo de engenheiros por documento de um para zero. A frase passou a permitir zero responsáveis. Na versão anterior, o texto continuava exigindo um engenheiro.')
b('Também retiramos exemplos resolvidos dos prompts, separamos o gabarito do contexto enviado à LLM e registramos cada rodada com seus parâmetros e textos. O avaliador confere se os pares estão completos e calcula os erros por classe. Assim, pudemos quantificar quantas histórias válidas o modelo rejeitou.')
page('4.3 Comparação das implementações')
table('Tabela 3. Diferenças entre as duas primeiras rodadas',['Aspecto','Primeira versão (main)','Versão ampliada (dev/giulia)'],[
['Extração','33 relações catalogadas. Regras diretas redigidas para o domínio.','41 relações. Geração das quantidades nos dois sentidos e verificação das heranças.'],
['Casos e instruções','15 histórias e exemplos de violações no contexto, alguns muito próximos aos casos avaliados.','24 histórias, inclusive controles válidos e casos de fronteira. Retirada dos exemplos resolvidos.'],
['Acertos de status','Sem regras, 7/15. Com regras, 15/15.','Sem regras, 14/24. Com regras, 17/24.'],
['Contribuição','Demonstrou a viabilidade do auditor com regras curtas e forneceu uma primeira referência.','Tornou a extração mais verificável e expôs falsos positivos em situações permitidas.']
],[3.2,6.15,6.65])
b('Doze histórias mantiveram texto e gabarito idênticos. Nesse subconjunto, os acertos sem regras passaram de 6 para 7 e os acertos com regras, de 12 para 9. A diferença persiste mesmo nesse grupo, mas a revisão modificou várias instruções ao mesmo tempo.')
sub('4.4 Terceiro experimento com as mesmas 24 histórias')
table('Tabela 4. Intervenções no terceiro experimento',['Condição','Informação fornecida ao modelo'],[
['A · Sem regras','Conhecimento geral de engenharia de requisitos. O campo de identificador deve permanecer nulo.'],
['B · Regras simples','Redação curta da primeira versão para R1, R2, R4, R5 e R6. Conservamos a indicação de derivação em R2 e a obrigação inversa de R5 para igualar o conteúdo normativo.'],
['C · Bidirecionais','Mesmas obrigações de B. A redação gerada explicita as duas pontas, inclusive quando o limite inferior é zero.'],
['D · Com exemplos','Mesmo texto de C e três exemplos de empréstimos de biblioteca. Eles ilustram um caso válido, uma omissão e uma contradição, com identificadores próprios.']
],[4.55,11.45])
b('B adapta a escrita da main. Ela conserva as sete regras de classificação e de estrutura da versão ampliada. Assim, B e C permitem comparar a redação das multiplicidades. C e D permitem examinar o efeito de incluir exemplos. A comparação histórica das branches atende a outra pergunta, sobre a evolução do sistema completo.')
b(f'Usamos {M["model"]} com temperatura zero e saída JSON. As consultas não compartilham histórico. Conferimos os prompts, o modelo, os parâmetros, os textos e os gabaritos antes de reutilizar as 48 respostas de A e C da segunda rodada. Executamos B e D em ordem alternada por história. A comparação reúne 96 decisões em dois momentos de coleta.')


page('5 Resultados das quatro condições')
b('A condição D obteve a maior acurácia geral (75,0%) e a maior acurácia balanceada (68,8%). B e C empataram com 17 acertos. Cada uma sinalizou 23 histórias como violações. B e C encontraram todas as omissões. D perdeu duas delas, mas reconheceu três histórias válidas a mais.')
table('Tabela 5. Classificação por condição. A classe positiva é violação.',['Condição','Acertos','Violações detectadas','Violações ignoradas','Alarmes falsos','Válidas aceitas','Acurácia balanceada'],[
[l,frac(cs[i],24),*map(str,scores(l)),q(ba[i])] for i,l in enumerate(letters)],[2,3,2.4,2.35,1.8,1.85,2.6],9)
b('A acurácia geral atribui o mesmo peso a cada história. A balanceada calcula a média entre a fração de violações detectadas e a fração de histórias válidas aceitas. Como há 16 violações e oito histórias válidas, um auditor que sempre indique violação acerta 66,7% dos casos, mas alcança apenas 50% de acurácia balanceada.')
chart()
sub('5.1 Acertos por categoria')
table('Tabela 6. Histórias com status correto em cada grupo',['Grupo','Casos','A','B','C','D'],[[title,len(group(cat)),*counts(group(cat))] for cat,title in cats],[6.1,2.3,1.9,1.9,1.9,1.9])

page('6 Comparações pareadas e consumo de tokens')
sub('6.1 Em quais histórias a decisão mudou?')
table('Tabela 7. Mudanças de acerto nos mesmos casos. Os números identificam as histórias US.',['Comparação','Erros corrigidos','Novos erros','Saldo'],[
[a+' → '+z, display(cases(a,z)),display(cases(z,a)),f'{len(cases(a,z))-len(cases(z,a)):+}'] for a,z in ['AC','BC','CD']],[3.2,5.55,5.55,1.7])
b('A tabela mostra os números das histórias. Ao passar de B para C, o modelo corrigiu US-02 e passou a errar US-03. O empate esconde essa troca. Ao passar de C para D, aceitou corretamente três histórias válidas, mas deixou de identificar duas violações. O saldo de um acerto equivale a 4,2 pontos percentuais.')
sub('6.2 Rastreabilidade')
table('Tabela 8. Acertos por campo da resposta',['Critério','A','B','C','D'],[[label,*[str(metrics[l][key]['correct'])+'/'+str(metrics[l][key]['total']) if metrics[l][key] else 'N/A' for l in letters]] for key,label in [
('tipo_erro_accuracy','Tipo de erro ou ausência de erro'),('entity_on_omissions','Classe esperada nas omissões'),('restriction_identification_rate','Regra nas violações reais'),('strict_accuracy','Status e regra em conjunto')]],[6.4,2.4,2.4,2.4,2.4])
b('O índice conjunto exige o status correto e uma regra aceita, ou um identificador nulo em histórias válidas. Em A, o modelo foi instruído a deixar o identificador sempre nulo. Por isso, as métricas que dependem dele são inaplicáveis. Uma condição pode citar a regra correta em todas as violações e ainda gerar alarmes falsos.')
sub('6.3 Volume processado')
table('Tabela 9. Tokens registrados nas 24 respostas finais de cada condição',['Condição','Entrada','Saída','Total','Por história','Razão sobre A'],[
[l,n(d['tokens']['prompt_total']),n(d['tokens']['candidates_total']),n(tok[i]),f(tok[i]/24),f(tok[i]/tok[0],2)+'×'] for i,(l,d) in enumerate(metrics.items())],[2.5,2.55,2.3,2.45,3,3.2])
b(f'D consumiu {n(tok[3]-tok[2])} tokens adicionais em relação a C ({pct(tok[3]-tok[2],tok[2])}). Os totais consideram as 96 respostas finais. Excluímos as tentativas descartadas, entre elas a primeira resposta de C em US-23, que usou um nome de campo incorreto. A repetição manteve o diagnóstico de R5.')

page('7 Análise dos diagnósticos')
sub('7.1 O mesmo vínculo pode ser lido em dois sentidos')
b('US-01 começa com “O Requirements Engineer Ana é responsável pelo Requirement Document DR-01”. A condição B afirmou que o texto não qualificava Ana como engenheira. A condição C afirmou que faltava um responsável pelo documento. As duas respostas citaram R1, mas cada uma ignorou uma parte diferente da mesma frase. A e D aceitaram a história.')
b('Em US-03, o campo de status de C acusou omissão de R1. A justificativa reconheceu que Joana respondia pelo documento e terminou com “Portanto, status valido.” Conservamos o erro registrado no campo estruturado. Um JSON que passa pela validação de formato ainda pode trazer uma conclusão incompatível com a explicação.')
sub('7.2 Um participante presente pode ter um vínculo ausente')
b('Em US-06, Beatriz demonstra interesse pelo artefato. O texto não informa quem forneceu o requisito. Em US-07 ocorre o inverso. Ricardo forneceu o requisito, mas não há declaração de interesse no artefato. Os nomes estão presentes nas duas histórias. A diferença está nos verbos e nos objetos a que eles se referem.')
table('Tabela 10. Evidências examinadas pelo modelo nos casos de omissão',['Caso','O que a história afirma','O que falta','Decisão em D'],[
['US-05','DR-05 reúne um artefato de requisito.','Responsável pelo documento (R1).','Identificou a falta de engenheiro.'],
['US-06','Beatriz demonstra interesse em RA-06.','Fonte do requisito RQ-06 (R2).','Citou R1, R6, R4 e R5. Aceitou a história sem conferir R2 na justificativa.'],
['US-07','Ricardo forneceu RQ-07.','Interesse por RA-07 (R5).','Citou R1, R6, R4 e R2. Aceitou a história sem conferir R5 na justificativa.']
],[1.65,4.7,4,5.65],9.4)
b('B e C detectaram as três omissões. Em D, o exemplo de biblioteca mostrava a ausência do leitor, uma pessoa não mencionada. Os casos US-06 e US-07 exigiam perceber a falta de uma ligação entre pessoas e objetos já citados. Essa diferença sugere um teste com novos exemplos que representem vínculos ausentes. O resultado atual não identifica a causa do erro.')
sub('7.3 Violações de limite máximo')
b('US-09 associa um artefato a dois requisitos. US-11 inclui o mesmo artefato em dois documentos. A aceitou ambas. B, C e D identificaram R4 e R6, respectivamente. Nesses casos, a frase simples bastou para o modelo recuperar o limite que o conhecimento geral deixou passar.')
b('Já em US-21, todas as condições rejeitaram um artefato que não pertence a documento algum. R6 permite zero documentos por artefato. O mínimo de um artefato por documento só se aplica quando há um documento. A inversão dessa obrigação persistiu mesmo quando o prompt explicitou as duas direções.')
page('8 Questões de competência e limitações')
table('Tabela 11. Respostas às questões de competência da proposta',['Questão','Evidência e alcance'],[
['QC1. As multiplicidades são extraídas do OWL?', 'Atendimento parcial. Usamos o JSON do OntoUML e geramos as quantidades nas duas pontas de cinco relações. A seleção e os verbos são manuais. A rota TONTO, OWL/gUFO e rdflib ficou fora da implementação.'],
['QC2. O modelo detecta omissões?', 'Nas cinco histórias com omissão, os acertos de status foram '+', '.join(l+' = '+str(v) for l,v in zip(letters,counts(group('omissao'))))+'. A Tabela 8 discrimina o acerto da classe que falta.'],
['QC3. Detecta contradições de multiplicidade?', 'Nos excessos de US-09 e US-11 e nas negações de US-20 e US-23, os acertos de status foram '+', '.join(l+' = '+str(v)+'/4' for l,v in zip(letters,counts([s for s in S if s['id'] in ['US-09','US-11','US-20','US-23']])) )+'.'],
['QC4. Qual é o custo e a precisão?', 'A precisão dos alertas foi 87,5% em A, 69,6% em B e C e 77,8% em D. A emitiu só oito alertas e ignorou nove violações. B consumiu 1.690 tokens a menos que C para a mesma acurácia.']
],[5.3,10.7],9.5)
sub('8.1 Limitações e próximos testes')
b('A comparação controla as histórias, o gabarito, o identificador do modelo e a temperatura. B preserva a concisão da primeira versão, mas não reproduz o prompt original. C e D diferem pela inclusão dos exemplos, que também aumentam o tamanho do contexto. As coletas ocorreram em momentos distintos e cada condição tem uma decisão final por caso.')
b('O conjunto é pequeno, sintético e contém frases com estruturas semelhantes. Repetir as consultas com histórias inéditas, variar a ordem dos exemplos e submeter as justificativas a avaliadores independentes permitiria investigar estabilidade e afirmações sem suporte. O experimento mede a conformidade textual com as regras selecionadas e não prova a consistência lógica do modelo completo.')
sub('8.2 Como reproduzir a comparação')
b('O programa scripts/controlled.py compara os manifestos em runs/v2 e runs/v3 e usa os respectivos arquivos results_raw.json. O comando python scripts/controlled.py evaluate recalcula as métricas das quatro condições sem consultar a API.')
sub('8.3 Aplicação à análise de requisitos de sistemas')
b('Os casos testam a documentação do requisito e as relações previstas no ReqON. Uma história pode indicar corretamente a fonte, o responsável e o artefato e ainda descrever uma função inadequada para o sistema. Avaliar se um recibo deve ser emitido após o pagamento, por exemplo, exigiria regras de negócio adicionais.')
page('9 Qual implementação atende melhor ao objetivo?')
sub('9.1 Aderência à proposta de engenharia')
b('A segunda implementação, na branch dev/giulia, é a que mais se aproxima do objetivo original. Ela mantém o vínculo entre o modelo de referência e as instruções enviadas à LLM quando os limites mudam. Também permite separar as falhas de detecção dos alarmes indevidos e oferece uma interface de diálogo para investigar um diagnóstico. As duas versões deixam pendente a extração a partir de OWL/gUFO.')
b('O principal mérito da main foi mostrar a viabilidade da ideia com regras curtas e um programa simples. Seu desempenho perfeito no primeiro conjunto justifica estudar a estratégia, mas a proximidade entre exemplos e testes impede usar esse resultado como prova de superioridade. No conjunto controlado, a formulação curta adaptada e a bidirecional acertaram a mesma quantidade de histórias.')
sub('9.2 Escolha da configuração para o auditor')
b('Para uma triagem em que deixar uma violação passar tem custo elevado, B foi a alternativa mais econômica entre as que detectaram os 16 problemas. Ela consumiu 1.690 tokens a menos que C. A equipe, porém, teria de revisar sete alarmes indevidos. Uma melhoria técnica seria gerar a redação curta de B a partir dos limites lidos pela segunda implementação e testar novamente essa combinação.')
b('Para apoiar a revisão cotidiana, D apresentou o melhor equilíbrio observado. Em relação a C, evitou três alarmes falsos e perdeu duas omissões. O ganho líquido foi de uma história. Uma escolha responsável depende de quanto custa cada erro para a equipe, especialmente quando o problema está em um vínculo ausente entre pessoas e artefatos já mencionados.')
sub('9.3 Conclusão')
b('A ontologia ajudou a LLM a reconhecer obrigações que o conhecimento geral deixou passar. Seu valor para o analista está em explicitar por que um vínculo precisa ser conferido. Recomendamos que o auditor indique a regra, os participantes e a passagem que sustenta cada alerta. A decisão de alterar o requisito cabe à equipe de análise.')
sub('Referências')
for text in [old[104],old[105],old[106], '[4] CAMPOS, M. L. M. Engenharia de Ontologias. UFRJ, Instituto de Computação, 2026.2. Materiais de aula sobre UFO-A, generalização e especialização e relações parte-todo.', '[5] MILLER, P. H. e TAFURI, G. Auditoria de requisitos de software baseada em restrições ontológicas (OntoUML/TONTO) e LLMs. Proposta de trabalho final. UFRJ, 2026.2.']:
 p=b(text);p.paragraph_format.line_spacing=1.02
 for r in p.runs:r.font.size=Pt(9.4)

page('Apêndice A — Decisão por história')
b('A usa conhecimento geral. B apresenta as regras simplificadas. C explicita as duas direções e D acrescenta exemplos a C. V indica uma história válida, O indica omissão e X indica contradição. A barra no gabarito separa regras alternativas aceitas.')
subjects=['Ana e DR-01','Carlos e DR-02','Joana e DR-03','Marcos e DR-04','Responsável ausente','Origem do requisito','Interesse pelo artefato','Conteúdo não informado','Dois requisitos','Dupla classificação','Dois documentos','Naturezas disjuntas','Dois tipos kind','Rigidez invertida','Papel sem dependência','Identidade ausente','Simples e composto','Interesse de Helena','Ficha de pagamento','Nenhum requisito','Artefato sem documento','Natureza não listada','Interesse negado','Papel de revisor']

def desc(p,gt=False):
 typ={'nenhum':'V','omissao':'O','contradicao':'X'}[p['tipo_erro']]
 rule=p['restricao_violada']
 if gt and p.get('restricoes_aceitas'):rule='/'.join(p['restricoes_aceitas'])
 return typ+(' · '+rule if rule else '')
rows=[[s['id'],subject,desc(s['ground_truth'],True)]+[desc(pred(s,l)) for l in letters] for s,subject in zip(S,subjects)]
table(None,['Caso','Foco da história','Gabarito','A','B','C','D'],rows,[1.4,4.15,2.75,1.1,2.2,2.2,2.2],9)
for i,s in enumerate(S,1):
 for j,l in enumerate(letters,3):
  if not ok(s,l):set_cell_shading(doc.tables[-1].cell(i,j),'FCE7D5')
b('O fundo laranja marca divergências de status. Em uma história com violação, trocar o tipo de erro ou o identificador pode preservar o acerto de status. A Tabela 8 avalia esses campos separadamente.')
doc.core_properties.title=title
doc.core_properties.author='Pedro Hable Miller e Giulia Tafuri'
doc.core_properties.subject='Comparação controlada de quatro condições em 24 histórias de requisitos'
doc.save(REPO_ROOT/'report/Relatorio_Auditoria_User_Stories_UFO_v3.docx')
