(() => {
  const $ = id => document.getElementById(id);
  const banco = JSON.parse($('itens').textContent);
  const painel = $('treino');
  const temas = banco.slice(0,4).map(q=>q.tema);
  const nome = ['Matemática','Português','Física','Geografia'];
  const plano = ['Compare porcentagem inicial e restante usando uma tabela de 100 partes.',
    'Separe a tese das evidências em um parágrafo de opinião.',
    'Converta minutos em horas antes de dividir a distância pelo tempo.',
    'Converta a distância do mapa para centímetros reais e depois para km.'];
  let fila, falhas, acertos, rodada, revisao, pos;
  function botao(texto,acao,classe='cta') {
    const b=document.createElement('button');
    b.textContent=texto;
    b.onclick=acao;
    b.className=classe;
    painel.append(b);
  }
  function inicio(r) {
    rodada=r;
    fila=[0,1,2,3].map(i=>4*r+i);
    revisao=false;
    iniciar();
  }
  function iniciar() {
    pos=acertos=0;
    falhas=[];
    perguntar();
  }
  function foco() {
    painel.tabIndex=-1;
    painel.focus({preventScroll:true});
    if(innerWidth<781 || painel.getBoundingClientRect().top<0) painel.scrollIntoView();
  }
  function perguntar(){
    const id=fila[pos], q=banco[id];
    painel.innerHTML='<strong>'+nome[id%4]+' · '+(pos+1)+' de '+fila.length+'</strong><progress aria-label="Questões respondidas" max="'+fila.length+'" value="'+pos+'"></progress><h3></h3>';
    painel.querySelector('h3').textContent=q.texto;
    q.opcoes.forEach((op,j)=>botao('ABCD'[j]+'   '+op,async()=>{
      const botoes=[...painel.querySelectorAll('button')];
      botoes.forEach(b=>b.disabled=true);
      painel.querySelector('.falha')?.remove();
      let d;
      try{
        const r=await fetch('/prepara/corrigir',{method:'POST',body:new URLSearchParams({item:id,resposta:j}),signal:AbortSignal.timeout(15000)});
        if(!r.ok)throw Error();
        d=await r.json();
      }catch{
        botoes.forEach(b=>b.disabled=false);
        painel.insertAdjacentHTML('beforeend','<p class="falha">Não foi possível corrigir. Confira sua conexão e tente de novo.</p>');
        return;
      }
      const ok=d.correta===j;
      if(ok) acertos++;
      else {falhas.push(id%4);botoes[j].classList.add('errada');}
      botoes[d.correta].classList.add('certa');
      painel.querySelector('progress').value=pos+1;
      const texto=document.createElement('p');
      texto.textContent=(ok?'Você acertou! ':'Resposta '+ 'ABCD'[d.correta]+'. ')+d.explicacao+' '+d.tarefa;
      painel.append(texto);
      botao(pos+1<fila.length?'Próxima questão →':'Ver resultado →',()=>++pos<fila.length?perguntar():fim());
      texto.tabIndex=-1;
      texto.focus();
    },'alternativa'));
    foco();
  }
  function fim(){
    painel.innerHTML='<strong>'+ (revisao?'Revisão':'Rodada '+(rodada+1))+'</strong><h2>'+acertos+' de '+fila.length+' acertos</h2>';
    if(!revisao){
      const codigo=temas.map((_,k)=>falhas.includes(k)?'B':'A').join('');
      painel.insertAdjacentHTML('beforeend','<p>Código da turma · <b>'+codigo+'</b><br><small>Compartilhe apenas com seu professor. A indica acerto e B indica erro, na ordem das questões.</small></p>');
    }
    if(falhas.length) {
      painel.insertAdjacentHTML('beforeend','<h3>Revise primeiro</h3>');
      falhas.forEach(k=>painel.insertAdjacentHTML('beforeend','<p><b>'+temas[k]+'</b> · '+plano[k]+'</p>'));
    } else painel.insertAdjacentHTML('beforeend','<p>Você acertou todas. Experimente uma nova rodada.</p>');
    if(!revisao) botao(falhas.length?'Treinar meus erros →':'Fazer reforço →',()=>{
      fila=(falhas.length?falhas:[0,1,2,3]).map(k=>8+4*rodada+k);
      revisao=true;
      iniciar();
    });
    botao('Fazer rodada '+(2-rodada),()=>inicio(1-rodada),'prof');
    foco();
  }
  botao('Começar rodada 1 →',()=>inicio(0));
  botao('Começar rodada 2 →',()=>inicio(1),'prof');
  const saida=$('relatorio');
  function gerar(demo){
    const codigos=$('codigos').value.toUpperCase().trim().split(/[\s,]+/);
    if(codigos.some(c=>!/^[AB]{4}$/.test(c))){
      saida.textContent='Use quatro letras A ou B por aluno, separando os códigos com espaços.';
      return;
    }
    const n=codigos.length;
    const linhas=temas.map((tema,i)=>({tema,i,erros:codigos.filter(c=>c[i]==='B').length})).sort((a,b)=>b.erros-a.erros);
    saida.innerHTML='<h2>Prepara · '+(demo?'Exemplo · ':'')+n+' respostas</h2><p>Erros por assunto, em ordem de prioridade. Uma questão por assunto é uma indicação inicial.</p>';
    linhas.forEach(({tema,i,erros})=>{
      saida.insertAdjacentHTML('beforeend','<h3>'+tema+' · '+erros+' de '+n+'</h3><progress aria-label="Erros em '+tema+'" value="'+erros+'" max="'+n+'"></progress>'+(erros?'<p>'+plano[i]+'</p>':''));
    });
    const imprimir=document.createElement('button');
    imprimir.textContent='Imprimir ou salvar em PDF';
    imprimir.className='cta';
    imprimir.onclick=()=>window.print();
    saida.append(imprimir);
    saida.scrollIntoView();
  }
  $('demo').onclick=()=>{$('codigos').value='ABBA BABA BAAB BBBA AABA';gerar(true);};
  $('gerar').onclick=()=>gerar(false);
  $('codigos').oninput=()=>saida.replaceChildren();
})();
(() => {
  const form = document.querySelector('#proposta');
  const pedido = document.querySelector('#pedido');
  const texto = pedido.querySelector('textarea');
  const copiar = pedido.querySelector('button');
  form.oninput = () => {pedido.hidden = true;};
  form.onsubmit = e => {
    e.preventDefault();
    const dados = new FormData(form);
    const turmas = Number(dados.get('turmas'));
    const alunos = Number(dados.get('alunos'));
    if(alunos<turmas) {
      form.elements.alunos.setCustomValidity('Informe o total de estudantes de todas as turmas.');
      form.reportValidity();
      form.elements.alunos.setCustomValidity('');
      return;
    }
    texto.value = 'Olá! Quero uma proposta do Prepara para nossa instituição ('+dados.get('tipo')+'). Temos '+turmas+(turmas===1?' turma':' turmas')+' e '+alunos+(alunos===1?' estudante':' estudantes')+'. Podemos agendar uma demonstração e conversar sobre valores?';
    pedido.hidden = false;
    copiar.textContent = 'Copiar mensagem';
    texto.focus();
  };
  copiar.onclick = async () => {
    try {await navigator.clipboard.writeText(texto.value);copiar.textContent='Mensagem copiada';}
    catch {texto.select();copiar.textContent='Texto selecionado. Use a opção Copiar do aparelho.';}
  };
})();
