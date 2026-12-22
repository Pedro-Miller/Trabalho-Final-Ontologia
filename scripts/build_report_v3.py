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
b('Este artigo investiga o efeito da explicitação de restrições ontológicas sobre a análise de requisitos por grandes modelos de linguagem (LLMs). Partindo de um estudo inicial com a ontologia ReqON, comparamos quatro configurações de um auditor baseado no Gemini em 24 histórias sintéticas, das quais 16 continham violações. Sem acesso às regras, o auditor detectou sete violações e produziu um falso positivo. Com regras simplificadas ou bidirecionais, detectou as 16 violações e classificou incorretamente sete das oito histórias válidas. A inclusão de exemplos de outro domínio reduziu os falsos positivos para quatro, mas duas omissões passaram despercebidas. A explicitação das regras favoreceu a detecção de violações neste conjunto. A inclusão de exemplos modificou o equilíbrio entre sensibilidade e especificidade.')
h('1 Introdução')
b('A análise de requisitos depende da distinção entre entidades e relações que a linguagem cotidiana frequentemente aproxima. Na ReqON [1], uma parte interessada pode manifestar interesse pelo artefato que descreve um requisito. Essa associação, por si só, é insuficiente para identificar quem forneceu o requisito. Um auditor que confunda as duas relações pode aceitar uma especificação cuja fonte permanece indeterminada.')
b('Duarte et al. [1] propuseram ontologias para representar o software, seus requisitos e o uso desses requisitos em tempo de execução. Neste trabalho, usamos as distinções entre requisito, artefato e participante para investigar se uma LLM identifica vínculos ausentes ou contraditórios em histórias de usuário.')
b('Primeiro, comparamos respostas com e sem regras em 15 histórias. Depois, ampliamos o conjunto para 24 e geramos as expressões de multiplicidade a partir da ontologia. Por fim, fixamos as histórias e os gabaritos para avaliar o efeito da redação das regras e da inclusão de exemplos.')
sub('1.1 Questão de pesquisa e contribuição')
b('A questão de pesquisa é em que medida a inclusão de restrições ontológicas permite distinguir omissões documentais, contradições e descrições válidas. A comparação considera a classificação de cada história, a correspondência entre o diagnóstico e a regra aplicável e o consumo de tokens. O desenho pareado permite identificar quais decisões mudam mesmo quando a acurácia agregada permanece constante.')
page('1.2 Desenho inicial e delimitação do estudo')
sub('Especificação do auditor')
b('O desenho inicial previa descrever as classes e relações do domínio em TONTO, linguagem textual para modelos OntoUML. A exportação para OWL com o vocabulário gUFO permitiria ler o grafo com a biblioteca RDFLib e extrair as multiplicidades. O auditor traduziria esses limites em instruções para a LLM decidir se uma história de requisitos respeitava as obrigações do domínio.')
b('Para testar a contribuição das regras, apresentamos a mesma história ao modelo sob diferentes condições de contexto e confrontamos o diagnóstico com um gabarito. Por exemplo, se um documento exige pelo menos um engenheiro responsável, silenciar sobre o responsável caracteriza uma omissão documental. Afirmar que o documento não tem responsável contradiz a regra. O gabarito distingue as duas situações.')
sub('Seleção do domínio e reutilização do ReqON')
b('Escolhemos o ReqON [1, 3] por distinguir requisitos, artefatos, documentos e pessoas envolvidas na elicitação. Essas distinções permitem testar, por exemplo, se o modelo percebe a diferença entre obter um requisito de uma pessoa e registrar que ela tem interesse no artefato que o descreve. A reutilização concentrou o trabalho na auditoria e forneceu um modelo de referência comum às duas implementações.')
sub('Representação e extração das restrições')
b('O catálogo representa cada classe por um identificador e informa, em cada extremidade de uma associação, a classe participante e sua multiplicidade. Escolhemos a representação JSON porque esses elementos permitem recuperar as obrigações necessárias à auditoria e rastreá-las até a relação correspondente no modelo.')
b('O mapeamento dos estereótipos exigiu uma etapa de interpretação, descrita na seção 3.1.')
sub('Protocolo de interação e avaliação')
b('Uma conversa permite pedir explicações e testar reparos, mas uma pergunta anterior pode influenciar a próxima resposta. Para comparar as condições, usamos consultas isoladas com histórias e gabaritos fixos. A segunda implementação manteve o diálogo em um programa separado. As respostas interativas servem à exploração qualitativa e ficam fora das métricas.')
b('A comparação quantitativa abrange a classificação, o tipo de erro, o identificador da regra e o consumo de tokens. A análise qualitativa examina se as justificativas encontram suporte no texto da história. A estimação de uma taxa de alucinações exigiria critérios de anotação e avaliação independente dessas justificativas.')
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
b('A disjunção determina quais classificações são incompatíveis para um mesmo indivíduo. A cobertura determina se as subclasses enumeradas esgotam as possibilidades de classificação. Em R3, todo artefato pertence a exatamente uma das classes simples e composto. Em R8, um artefato pertence a no máximo uma das três classes de natureza listadas. Por isso, US-22 pode descrever um artefato simples cuja natureza está fora dessa lista. Em US-10, as classificações de artefato de requisito e documento de requisitos violam as duas disjunções por herança.')
b('Em uma relação parte–todo, a agregação identifica os elementos que constituem o todo. A multiplicidade indica quantos vínculos cada participante pode manter. Em R6, um documento reúne ao menos um artefato de requisito e cada artefato pode pertencer a zero ou um documento. Assim, um artefato sem documento satisfaz R6, enquanto um artefato compartilhado por dois documentos viola seu limite superior. A auditoria considera apenas as restrições selecionadas do ReqON.')
page('3 Método experimental')
sub('3.1 Regras de modelagem e procedência')
b('Na fundamentação ontológica do modelo [2], um tipo rígido caracteriza o indivíduo durante toda a sua existência. Um papel é anti-rígido e depende de uma relação. Uma pessoa pode deixar de exercer o papel de revisor ao encerrar sua participação em uma revisão e continuar sendo a mesma pessoa. Esse critério orienta a avaliação das hierarquias e dependências da Tabela 2.')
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
page('4 Implementação do auditor de requisitos')
sub('4.1 Primeira implementação com regras redigidas manualmente')
b('Na primeira versão, o extrator em Python percorreu os pacotes do ReqON, resolveu os identificadores das classes e catalogou 33 relações. Para cinco relações de interesse, o programa associou o identificador a uma frase preparada pelos autores. As frases e as expressões formais estavam fixadas no código. O extrator também leu os conjuntos de generalização e incorporou as cinco metarregras de UFO.')
b('O programa reuniu as 12 regras em um bloco de texto. Para cada história, gerou duas consultas independentes. Ambas pediam ao Gemini que decidisse se havia violação e justificasse o diagnóstico. Na primeira, o modelo dispunha apenas do texto da história e das instruções de auditoria. Na segunda, recebia também as regras e exemplos resolvidos. Registramos as 30 respostas em formato estruturado e comparamos cada veredito com o gabarito definido antes da consulta.')
sub('Resultados e limites do estudo inicial')
b('Na primeira rodada, a inclusão das restrições elevou os acertos de 7/15 para 15/15 e o consumo de 7.755 para 25.418 tokens. Em US-12, por exemplo, o modelo sem contexto admitiu que um documento fosse também um item de informação. Com as regras do ReqON, reconheceu a disjunção entre essas classes. O caso ilustra a contribuição de uma escolha de modelagem específica do domínio para a interpretação do requisito.')
b('Dois fatores limitam a interpretação dos 15 acertos. O exemplo de R4 usava os identificadores RQ-09a e RQ-09b da própria US-09. Os exemplos de R7a e R7c antecipavam as hierarquias testadas em US-13 e US-14. Além disso, a frase enviada à LLM podia permanecer inalterada mesmo quando a multiplicidade do modelo mudava.')
sub('4.2 Segunda implementação com geração das multiplicidades')
b('O filtro original registrava apenas a extremidade Task da relação “intends to operationalize”. Ao incluir o pacote GORO, o extrator recuperou também a extremidade Requirement. O catálogo passou de 33 para 41 relações e passou a identificar derivações e agregações. O auditor usou 12 regras em ambas as versões. Ampliamos o conjunto de 15 para 19 e depois para 24 histórias, incluindo casos válidos como o de um artefato sem documento.')
b('Mantivemos a escolha manual das cinco relações e dos verbos. O programa passou a ler os limites das duas extremidades e a gerar as expressões de quantidade. Em um teste local, alteramos o mínimo de engenheiros por documento de um para zero. A frase passou a permitir zero responsáveis. Na versão anterior, o texto continuava exigindo um engenheiro.')
b('Na segunda implementação, as duas condições passaram a compartilhar os critérios de omissão e contradição. Retiramos os exemplos resolvidos nessa etapa. O programa gravou o texto integral de cada consulta e verificou os campos obrigatórios da resposta. Somente na avaliação o veredito, o tipo de erro e a regra indicada foram comparados ao gabarito. Essa separação permitiu contar tanto violações ignoradas quanto alertas emitidos sobre histórias válidas.')
page('4.3 Comparação das implementações')
table('Tabela 3. Diferenças entre as duas primeiras rodadas',['Aspecto','Regras redigidas manualmente','Multiplicidades geradas do modelo'],[
['Extração','33 relações catalogadas. Regras diretas redigidas para o domínio.','41 relações. Geração das quantidades nos dois sentidos e verificação das heranças.'],
['Casos e instruções','15 histórias e exemplos de violações no contexto, alguns muito próximos aos casos avaliados.','24 histórias, inclusive controles válidos e casos de fronteira. Retirada dos exemplos resolvidos.'],
['Acertos de status','Sem regras, 7/15. Com regras, 15/15.','Sem regras, 14/24. Com regras, 17/24.'],
['Contribuição','Demonstrou a viabilidade do auditor com regras curtas e forneceu uma primeira referência.','Tornou a extração mais verificável e expôs falsos positivos em situações permitidas.']
],[3.2,6.15,6.65])
b('Entre as duas rodadas, doze histórias conservaram o texto e o gabarito. Nesse subconjunto, os acertos passaram de 6/12 para 7/12 sem regras e de 12/12 para 9/12 com regras. A coincidência dos itens reduz a influência da composição da amostra nessa comparação. As alterações simultâneas nas instruções e nos exemplos ainda impedem atribuir a variação a um único fator.')
sub('4.4 Terceiro experimento com as mesmas 24 histórias')
table('Tabela 4. Intervenções no terceiro experimento',['Condição','Informação fornecida ao modelo'],[
['A · Sem regras','Conhecimento geral de engenharia de requisitos. O campo de identificador deve permanecer nulo.'],
['B · Regras simples','Redação curta da primeira versão para R1, R2, R4, R5 e R6. Conservamos a indicação de derivação em R2 e a obrigação inversa de R5 para igualar o conteúdo normativo.'],
['C · Bidirecionais','Mesmas obrigações de B. A redação gerada explicita as duas pontas, inclusive quando o limite inferior é zero.'],
['D · Com exemplos','Mesmo texto de C e três exemplos de empréstimos de biblioteca. Eles ilustram um caso válido, uma omissão e uma contradição, com identificadores próprios.']
],[4.55,11.45])
b('A condição B conserva as sete regras de classificação e de estrutura da implementação ampliada. A comparação B–C examina, portanto, a redação das cinco regras de multiplicidade sob o mesmo conteúdo normativo. A comparação C–D mantém o texto das regras e acrescenta três exemplos resolvidos. Essa distinção delimita as inferências que podem ser feitas a partir de cada par.')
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
sub('6.1 Divergências de classificação por história')
table('Tabela 7. Mudanças de acerto nos mesmos casos. Os números identificam as histórias US.',['Comparação','Erros corrigidos','Novos erros','Saldo'],[
[a+' → '+z, display(cases(a,z)),display(cases(z,a)),f'{len(cases(a,z))-len(cases(z,a)):+}'] for a,z in ['AC','BC','CD']],[3.2,5.55,5.55,1.7])
b('As condições B e C obtiveram a mesma acurácia, com divergência em duas histórias. C corrigiu o diagnóstico de US-02 e introduziu um erro em US-03. Em relação a C, a condição D classificou corretamente três histórias válidas adicionais e deixou de detectar duas omissões. O saldo de um acerto corresponde a 4,2 pontos percentuais.')
sub('6.2 Rastreabilidade')
table('Tabela 8. Acertos por campo da resposta',['Critério','A','B','C','D'],[[label,*[str(metrics[l][key]['correct'])+'/'+str(metrics[l][key]['total']) if metrics[l][key] else 'N/A' for l in letters]] for key,label in [
('tipo_erro_accuracy','Tipo de erro ou ausência de erro'),('entity_on_omissions','Classe esperada nas omissões'),('restriction_identification_rate','Regra nas violações reais'),('strict_accuracy','Status e regra em conjunto')]],[6.4,2.4,2.4,2.4,2.4])
b('O índice conjunto exige o status correto e uma regra aceita, ou um identificador nulo em histórias válidas. Em A, o modelo foi instruído a deixar o identificador sempre nulo. Por isso, as métricas que dependem dele são inaplicáveis. Uma condição pode citar a regra correta em todas as violações e ainda gerar alarmes falsos.')
sub('6.3 Volume processado')
table('Tabela 9. Tokens registrados nas 24 respostas finais de cada condição',['Condição','Entrada','Saída','Total','Por história','Razão sobre A'],[
[l,n(d['tokens']['prompt_total']),n(d['tokens']['candidates_total']),n(tok[i]),f(tok[i]/24),f(tok[i]/tok[0],2)+'×'] for i,(l,d) in enumerate(metrics.items())],[2.5,2.55,2.3,2.45,3,3.2])
b(f'D consumiu {n(tok[3]-tok[2])} tokens adicionais em relação a C ({pct(tok[3]-tok[2],tok[2])}). Os totais consideram as 96 respostas finais. Excluímos as tentativas descartadas, entre elas a primeira resposta de C em US-23, que usou um nome de campo incorreto. A repetição manteve o diagnóstico de R5.')

page('7 Análise dos diagnósticos')
sub('7.1 Interpretação da relação de responsabilidade')
b('US-01 começa com “O Requirements Engineer Ana é responsável pelo Requirement Document DR-01”. A condição B afirmou que o texto não qualificava Ana como engenheira. A condição C afirmou que faltava um responsável pelo documento. As duas respostas citaram R1, mas cada uma ignorou uma parte diferente da mesma frase. A e D aceitaram a história.')
b('Em US-03, o campo de status de C acusou omissão de R1. A justificativa reconheceu que Joana respondia pelo documento e terminou com “Portanto, status valido.” Conservamos o erro registrado no campo estruturado. Um JSON que passa pela validação de formato ainda pode trazer uma conclusão incompatível com a explicação.')
sub('7.2 Distinção entre participante e vínculo obrigatório')
b('Em US-06, Beatriz demonstra interesse pelo artefato. O texto não informa quem forneceu o requisito. Em US-07 ocorre o inverso. Ricardo forneceu o requisito, mas não há declaração de interesse no artefato. Os nomes estão presentes nas duas histórias. A diferença está nos verbos e nos objetos a que eles se referem.')
table('Tabela 10. Evidências examinadas pelo modelo nos casos de omissão',['Caso','O que a história afirma','O que falta','Decisão em D'],[
['US-05','DR-05 reúne um artefato de requisito.','Responsável pelo documento (R1).','Identificou a falta de engenheiro.'],
['US-06','Beatriz demonstra interesse em RA-06.','Fonte do requisito RQ-06 (R2).','Citou R1, R6, R4 e R5. Aceitou a história sem conferir R2 na justificativa.'],
['US-07','Ricardo forneceu RQ-07.','Interesse por RA-07 (R5).','Citou R1, R6, R4 e R2. Aceitou a história sem conferir R5 na justificativa.']
],[1.65,4.7,4,5.65],9.4)
b('B e C detectaram as três omissões. Em D, o exemplo de biblioteca mostrava a ausência do leitor, uma pessoa não mencionada. Os casos US-06 e US-07 exigiam perceber a falta de uma ligação entre pessoas e objetos já citados. Essa diferença sugere um teste com novos exemplos que representem vínculos ausentes. O resultado atual não identifica a causa do erro.')
sub('7.3 Violações de limite máximo')
b('Em US-09 e US-11, o diagnóstico depende da identificação de um limite máximo. Um artefato descreve dois requisitos em US-09 e pertence a dois documentos em US-11. Na configuração A, ambas as histórias foram aceitas. Em B, C e D, o auditor identificou as violações de R4 e R6, respectivamente. Nos dois casos, a redação simplificada forneceu informação suficiente para o diagnóstico correto.')
b('Já em US-21, todas as condições rejeitaram um artefato que não pertence a documento algum. R6 permite zero documentos por artefato. O mínimo de um artefato por documento só se aplica quando há um documento. A inversão dessa obrigação persistiu mesmo quando o prompt explicitou as duas direções.')
page('8 Questões de competência e limitações')
table('Tabela 11. Respostas às questões de competência do estudo',['Questão','Evidência e alcance'],[
['QC1. As multiplicidades são extraídas do OWL?', 'Atendimento parcial. Usamos o JSON do OntoUML e geramos as quantidades nas duas pontas de cinco relações. A seleção e os verbos são manuais. A rota TONTO, OWL/gUFO e rdflib ficou fora da implementação.'],
['QC2. O modelo detecta omissões?', 'Nas cinco histórias com omissão, os acertos de status foram '+', '.join(l+' = '+str(v) for l,v in zip(letters,counts(group('omissao'))))+'. A Tabela 8 discrimina o acerto da classe que falta.'],
['QC3. Detecta contradições de multiplicidade?', 'Nos excessos de US-09 e US-11 e nas negações de US-20 e US-23, os acertos de status foram '+', '.join(l+' = '+str(v)+'/4' for l,v in zip(letters,counts([s for s in S if s['id'] in ['US-09','US-11','US-20','US-23']])) )+'.'],
['QC4. Qual é o custo e a precisão?', 'A precisão dos alertas foi 87,5% em A, 69,6% em B e C e 77,8% em D. A emitiu só oito alertas e ignorou nove violações. B consumiu 1.690 tokens a menos que C para a mesma acurácia.']
],[5.3,10.7],9.5)
sub('8.1 Limitações e próximos testes')
b('Usamos as mesmas histórias, o mesmo gabarito e o mesmo identificador de modelo. As coletas ocorreram em momentos distintos, com temperatura zero e uma única resposta final por história em cada condição. Esse desenho não permite estimar se o modelo repetiria o veredito em outra execução. B usa uma redação concisa adaptada da primeira versão. D acrescenta exemplos a C e, com eles, aumenta o tamanho do contexto.')
b('D acertou 18 das 24 histórias, uma a mais que B ou C. Em relação a C, emitiu três falsos positivos a menos e deixou passar duas omissões. A diferença de um acerto descreve o saldo desses erros nesta amostra.')
b('O conjunto é pequeno, sintético e contém frases com estruturas semelhantes. Repetir as consultas com histórias inéditas, variar a ordem dos exemplos e submeter as justificativas a avaliadores independentes permitiria investigar estabilidade e afirmações sem suporte. O experimento mede a conformidade textual com as regras selecionadas e não prova a consistência lógica do modelo completo.')
sub('8.2 Como reproduzir a comparação')
b('Cada observação corresponde a uma história em uma condição. Para repetir a avaliação, associam-se a resposta e o gabarito pelo identificador da história e verifica-se se há uma observação final para cada par. A matriz de confusão resulta do cruzamento entre o veredito esperado e o observado. O consumo por condição é a soma dos tokens de entrada e de saída informados pela API para essas respostas.')
sub('8.3 Aplicação à análise de requisitos de sistemas')
b('Os casos testam a documentação do requisito e as relações previstas no ReqON. Uma história pode indicar corretamente a fonte, o responsável e o artefato e ainda descrever uma função inadequada para o sistema. Avaliar se um recibo deve ser emitido após o pagamento, por exemplo, exigiria regras de negócio adicionais.')
page('9 Discussão e conclusão')
sub('9.1 Aderência das implementações ao objetivo de pesquisa')
b('A segunda implementação atende melhor ao objetivo de avaliar como a ontologia orienta o diagnóstico da LLM. Quando uma cardinalidade muda no modelo, o extrator atualiza a quantidade expressa no texto enviado ao auditor. O registro de cada consulta permite verificar qual regra o modelo recebeu ao produzir determinado alerta. Ambas as implementações realizaram a extração a partir da representação JSON do ReqON.')
b('Na primeira implementação, as regras permitiram ao auditor classificar corretamente as 15 histórias selecionadas. A ampliação do conjunto introduziu casos válidos que exigiam reconhecer situações permitidas pela ontologia. No conjunto comum de 24 histórias, as formulações simples e bidirecional obtiveram 17 acertos cada. Assim, a maior fidelidade da extração automática constitui uma vantagem de engenharia, enquanto o efeito da redação sobre a classificação depende do caso avaliado.')
sub('9.2 Síntese dos resultados')
b('B e C detectaram as 16 violações e emitiram sete falsos positivos. B consumiu 1.690 tokens a menos. Uma extensão do auditor consiste em gerar a redação compacta de B a partir das multiplicidades extraídas pela segunda implementação.')
b('Com exemplos independentes, D produziu três falsos positivos a menos que C e deixou passar duas omissões. O saldo de um acerto favorece D nesta amostra, embora a escolha da configuração dependa do custo relativo de cada tipo de erro.')

b('No conjunto avaliado, o principal benefício das restrições do ReqON foi tornar detectáveis violações de multiplicidade e vínculos obrigatórios que o modelo frequentemente aceitava sem contexto. Esse ganho coexistiu com a rejeição de descrições válidas. A utilidade de um auditor ontologicamente fundamentado depende, portanto, de localizar no requisito a evidência que sustenta cada alerta. Amostras de projetos reais e avaliações independentes das justificativas permitiriam estimar a extensão desse resultado para a prática da Engenharia de Requisitos.')
sub('Referências')
for text in (old[104], old[105], old[106]):
 p=b(text);p.paragraph_format.line_spacing=1.02; p.paragraph_format.space_after=Pt(2)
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
