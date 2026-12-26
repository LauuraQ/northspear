(() => {
  const quiz = document.querySelector('[data-quiz]');
  if (!quiz) return;
  const disciplines = {
    hema: ['ХЕМА', 'Историческое европейское фехтование',
      'Здесь можно разобрать приём из старинного трактата и проверить его в паре. Начните с занятия по длинному мечу или сабле и посмотрите, как меняется дистанция с разным оружием.'],
    isb: ['ИСБ', 'Исторический средневековый бой',
      'Попробуйте командную работу и борьбу за позицию. Начните с общей подготовки и упражнений на взаимодействие. К боям в доспехах переходят по мере готовности вместе с тренером.'],
    smb: ['СМБ', 'Современный мечевой бой',
      'Присмотритесь к коротким спортивным поединкам с мягким оружием. На первом занятии попросите показать, как двигаться со щитом и как судьи определяют результативный удар.']
  };
  const questions = [
    ['Какая тренировка вам интереснее?', {
      hema:'Разобрать технику дуэли и проверить её с партнёром',
      isb:'Вместе с командой удерживать строй и прикрывать друг друга',
      smb:'Провести несколько коротких поединков на очки'
    }],
    ['Что хочется взять в руки?', {
      smb:'Мягкий меч и лёгкий щит',
      hema:'Тренировочную саблю или длинный меч',
      isb:'Щит и оружие для боя в доспехах'
    }],
    ['Какой момент турнира хочется пересмотреть?', {
      isb:'Двое бойцов выручили товарища из окружения',
      smb:'За секунду до конца раунда участник сравнял счёт',
      hema:'Фехтовальщик одним движением отвёл клинок и ответил'
    }],
    ['Какое упражнение выберете в паре?', {
      hema:'Найти дистанцию, с которой можно достать соперника за один шаг',
      smb:'Успеть коснуться открытой цели и вернуться за щит',
      isb:'Сохранить равновесие в тесном контакте'
    }],
    ['Чем хотелось бы заняться между тренировками?', {
      isb:'Разобраться, как подгоняют доспех под бойца',
      hema:'Сопоставить рисунки из старой книги с записью своего боя',
      smb:'Разобрать судейские решения и подсчитать очки за раунд'
    }],
    ['Какой прогресс вы хотите заметить через месяц?', {
      smb:'Я быстрее реагирую на сигнал и точнее попадаю в цель',
      isb:'Я вижу, где нужна поддержка, и согласую движения с командой',
      hema:'Я распознаю замысел соперника и выбираю подходящую защиту'
    }],
    ['На какой мастер-класс вы бы записались?', {
      hema:'Как восстановить фехтовальную связку по трактату',
      isb:'Как действовать в группе на ристалище',
      smb:'Как построить тактику короткого боя с мягким мечом'
    }]
  ];
  const answers = [];
  let step = 0;
  function focusTitle() {
    const heading = quiz.querySelector('h3');
    heading.focus({preventScroll:true});
    const bounds = quiz.getBoundingClientRect();
    if (bounds.top < 85 || bounds.bottom > innerHeight) quiz.scrollIntoView({block:'start'});
  }
  function render(focus = true) {
    const [title, options] = questions[step];
    quiz.innerHTML = `
      <div class="quiz-controls">
        <span id="quiz-step" class="progress-text">Вопрос ${step + 1} из ${questions.length}</span>
        <button type="button" class="quiz-back" ${step ? '' : 'disabled'}>← Назад</button>
      </div>
      <progress value="${step + 1}" max="${questions.length}" aria-label="Ход теста"></progress>
      <h3 id="question" tabindex="-1" aria-describedby="quiz-step">${title}</h3>
      <div class="answers" role="group" aria-labelledby="question">
        ${Object.entries(options).map(([key, option]) => `<button type="button" value="${key}"
          ${answers[step] === key ? 'aria-pressed="true"' : ''}>${option}</button>`).join('')}
      </div>`;
    quiz.querySelector('.quiz-back').onclick = () => { step--; render(); };
    quiz.querySelectorAll('.answers button').forEach(button => {
      button.onclick = () => {
        answers[step] = button.value;
        if (step === questions.length - 1) result();
        else { step++; render(); }
      };
    });
    if (focus) focusTitle();
  }
  function result() {
    const score = {hema:0, isb:0, smb:0};
    answers.forEach(key => score[key]++);
    const best = Math.max(...Object.values(score));
    const choices = Object.keys(score).filter(k => score[k] === best);
    quiz.innerHTML = `<div class="eyebrow">Результат</div>
      <h3 tabindex="-1">${choices.length === 1 ? 'Попробуйте ' + disciplines[choices[0]][0] : 'Вам близки два направления'}</h3>
      ${choices.map(key => {
        const [name, title, text] = disciplines[key];
        return `<article data-result="${key}"><img class="result-photo ${key}" src="assets/img/club/${key}.webp" alt=""/>
          <div><strong class="num">${name} · ${best} из ${answers.length} ответов</strong><h4>${title}</h4>
          <p>${text}</p><a class="more" href="${key}.html">О направлении →</a></div></article>`;
      }).join('')}
      <div class="actions"><a class="btn" data-open-cities href="branches.html" aria-haspopup="dialog" aria-controls="city-picker">Выбрать город →</a>
      <button class="btn secondary" type="button">Пройти заново</button></div>
      <a class="more compare" href="articles/hema-isb-smb.html">Сравнить все три направления →</a>`;
    quiz.querySelector('button').onclick = () => { step = 0; answers.length = 0; render(); };
    focusTitle();
  }
  render(false);
  document.querySelector('.quiz-intro p').hidden = false;
})();
