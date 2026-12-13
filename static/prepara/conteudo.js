'use strict';
// Prática individual, disponível sem rede. O diagnóstico escolar usa outro banco no servidor.
const tracks = {
  'Provão Paulista': {
    order: [1, 0, 4, 2, 3],
    tip: 'Leia o comando e grife a palavra que muda o que a questão pede.',
    writing: 'Defenda uma posição sobre o tema com um exemplo da realidade de estudantes da rede pública.',
  },
  Enem: {
    order: [4, 1, 3, 0, 2],
    tip: 'Relacione os dados a uma situação do cotidiano e descarte uma alternativa explicando por quê.',
    writing: 'Inclua uma proposta de intervenção. Quem deve agir, como e para quê?',
  },
  Vestibular: {
    order: [0, 2, 1, 3, 4],
    tip: 'Resolva como se fosse uma questão discursiva. Justifique cada passo antes de conferir a resposta.',
    writing: 'Apresente sua tese e antecipe uma objeção. Responda a ela com um argumento.',
  },
  'Prova da escola': {
    order: [1, 0, 2, 3, 4],
    tip: 'Compare o método com o usado em aula e anote uma pergunta para o professor.',
    writing: 'Use uma ideia discutida em aula e explique como ela sustenta sua opinião.',
  },
  'Estudar por conta': {
    order: [0, 1, 4, 3, 2],
    tip: 'Crie um exemplo com algo que você já conhece. Explique a ideia sem olhar o caderno.',
    writing: 'Escolha um leitor e explique como a mudança afetaria a rotina dele.',
  },
};
const reading = [
  [
    'A escola deveria abrir a quadra aos domingos, pois faltam espaços de lazer no bairro.',
    'Qual é a proposta?',
    [
      'Abrir a quadra aos domingos',
      'Construir outra escola',
      'Cobrar pelo uso da quadra',
      'Faltam espaços de lazer',
    ],
    0,
    'A falta de espaços é o motivo usado para defender a abertura.',
  ],
  [
    'O ônibus deveria passar mais cedo porque os alunos estão perdendo a primeira aula.',
    'O que justifica a proposta?',
    [
      'Mudar o horário das aulas',
      'Há poucos motoristas',
      'Os alunos perdem a primeira aula',
      'O ônibus deve passar mais cedo',
    ],
    2,
    'O trecho depois de “porque” apresenta a razão da mudança.',
  ],
  [
    'Embora a instalação custe caro, a escola deve captar água da chuva para reduzir o consumo.',
    'Qual ideia o autor admite como obstáculo?',
    ['A chuva é rara', 'O custo da instalação', 'O aumento do consumo', 'A redução do consumo'],
    1,
    '“Embora” introduz um obstáculo que não anula a proposta.',
  ],
  [
    'Quase todos os livros emprestados são de ficção. Por isso, a biblioteca deveria ampliar essa coleção.',
    'Qual informação sustenta a conclusão?',
    [
      'Todos compram livros',
      'A biblioteca deve crescer',
      'A escola não tem biblioteca',
      'A maioria dos empréstimos é de ficção',
    ],
    3,
    'A primeira frase descreve a procura. “Por isso” introduz a conclusão.',
  ],
  [
    'Devemos criar uma horta, já que os alunos querem aprender sobre cultivo.',
    'Qual frase mantém o argumento original?',
    [
      'É preciso vender a colheita',
      'O interesse em cultivo justifica a horta',
      'Criar a horta já despertou interesse',
      'Aprender exige uma horta',
    ],
    1,
    'A expressão “já que” aponta o interesse como razão para a proposta.',
  ],
  [
    'O pátio deveria ter mais árvores. No último verão, os bancos ficaram vazios durante as horas de sol.',
    'Qual evidência reforçaria a proposta?',
    [
      'Os bancos têm a mesma cor',
      'A escola tem dois andares',
      'As áreas com sombra continuaram ocupadas',
      'O portão fecha às seis',
    ],
    2,
    'O uso dos locais sombreados ajuda a relacionar a falta de sombra ao abandono dos bancos.',
  ],
];
const EXERCISES = [];
function example(enunciado, alternativas, gabarito, explicacao, tarefa) {
  return { enunciado, alternativas, gabarito, explicacao, tarefa };
}
const quantities = [
  [60, 25, 24, 30, 3, 2],
  [80, 15, 12, 20, 4, 5],
  [120, 30, 45, 90, 5, 3],
  [90, 40, 16, 15, 6, 4],
  [150, 20, 60, 75, 7, 2],
  [200, 35, 28, 40, 8, 3],
];
for (const [index, [total, percent, km, minutes, cm, scale]] of quantities.entries()) {
  const done = (total * percent) / 100,
    speed = (km * 60) / minutes,
    distance = cm * scale;
  const q = reading[index];
  const choices = (values, unit = '') => {
    const sorted = values.slice().sort((a, b) => a - b);
    const rotated = sorted.slice(index % 4).concat(sorted.slice(0, index % 4));
    return [rotated.map((n) => n.toLocaleString('pt-BR') + unit), rotated.indexOf(values[0])];
  };
  EXERCISES.push(
    index % 2
      ? example(
          'Em uma feira, ' +
            done +
            ' dos ' +
            total +
            ' livros foram vendidos. Qual é a porcentagem de livros que ainda estão disponíveis?',
          ...choices([100 - percent, percent, 100 + percent, percent / 2], '%'),
          'A parte vendida corresponde a ' +
            done +
            ' ÷ ' +
            total +
            ' × 100 = ' +
            percent +
            '%. Restam ' +
            (100 - percent) +
            '%.',
          'Mostre como chegar ao mesmo resultado contando primeiro os livros disponíveis.',
        )
      : example(
          'De ' +
            total +
            ' estudantes, ' +
            percent +
            '% já entregaram o trabalho. Quantos ainda precisam entregar?',
          ...choices([total - done, done, total + done, total]),
          percent +
            '% de ' +
            total +
            ' são ' +
            done +
            '. Como queremos quem falta, fazemos ' +
            total +
            ' − ' +
            done +
            ' = ' +
            (total - done) +
            '.',
          'Refaça a conta multiplicando pelo percentual que falta.',
        ),
    example(
      '“' + q[0] + '” ' + q[1],
      ...q.slice(2),
      'Reescreva o argumento com suas palavras e separe a tese do motivo.',
    ),
    index % 2
      ? example(
          'Uma ciclista fez um trajeto de ' +
            km +
            ' km com velocidade média de ' +
            speed +
            ' km/h. Quanto tempo durou a viagem?',
          ...choices([minutes, minutes * 2, minutes / 2, minutes + 10], ' min'),
          'Divida a distância pela velocidade média. Para passar de horas para minutos, calcule ' +
            km +
            ' ÷ ' +
            speed +
            ' × 60 = ' +
            minutes +
            ' minutos.',
          'Se a velocidade caísse pela metade, como mudaria o tempo?',
        )
      : example(
          'Um ônibus percorre ' +
            km +
            ' km em ' +
            minutes +
            ' minutos, contando as paradas. Qual é a velocidade média?',
          ...choices([speed, speed * 2, speed / 2, speed + 5], ' km/h'),
          'Inclua as paradas. Para calcular em km/h, divida ' +
            km +
            ' por (' +
            minutes +
            ' ÷ 60). O resultado é ' +
            speed +
            ' km/h.',
          'Explique por que usamos o tempo total e como convertemos os minutos.',
        ),
    index % 2
      ? example(
          'Um caminho de ' +
            distance +
            ' km vai ser desenhado na escala 1 para ' +
            scale +
            '00.000. Qual será o comprimento no mapa?',
          ...choices([cm, cm * 10, cm * 100, cm / 2], ' cm'),
          'Na escala indicada, cada centímetro representa ' +
            scale +
            ' km. O desenho deve medir ' +
            distance +
            ' ÷ ' +
            scale +
            ' = ' +
            cm +
            ' cm.',
          'Explique como mudaria o desenho se cada centímetro representasse o dobro da distância.',
        )
      : example(
          'Num mapa de escala 1 para ' +
            scale +
            '00.000, dois pontos ficam a ' +
            cm +
            ' cm de distância. Qual é a distância real em linha reta?',
          ...choices([distance, distance * 10, distance * 100, distance / 2], ' km'),
          'Cada centímetro equivale a ' +
            scale +
            '00.000 cm, ou ' +
            scale +
            ' km. Multiplique ' +
            cm +
            ' por ' +
            scale +
            ' para obter ' +
            distance +
            ' km.',
          'Inverta a situação. Como encontrar a distância no papel a partir da real?',
        ),
  );
}
