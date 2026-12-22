// Checks the quizzes that src/quiz/integration.mjs renders.
const PASS = 0.85;

// Ignore differences that do not matter: spaces, quotes around the answer, a
// prompt sign and sudo.
const clean = (s) =>
  s
    .trim()
    .replace(/\s+/g, ' ')
    .replace(/^[`"“](.*)[`"”]$/, '$1')
    .replace(/^\$ /, '')
    .replace(/^sudo /, '')
    .replace(/\.$/, '');

const matches = (value, answers) =>
  answers.some(({ text, anyCase }) =>
    anyCase
      ? clean(value).toLowerCase() === clean(text).toLowerCase()
      : clean(value) === clean(text),
  );

for (const form of document.querySelectorAll('form.quiz')) {
  const questions = [...form.querySelectorAll('.quiz-question')];
  const result = form.querySelector('.quiz-result');
  const again = form.querySelector('button[type="reset"]');
  const check = form.querySelector('button[type="submit"]');

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    let open = 0;
    for (const question of questions) {
      if (question.dataset.state) continue;
      const typed = question.querySelector('input[type="text"]');
      const chosen = question.querySelector('input:checked');
      if (typed ? !typed.value.trim() : !chosen) {
        open += 1;
        continue;
      }
      const right = typed
        ? matches(typed.value, JSON.parse(typed.dataset.answers))
        : chosen.value === '1';
      question.dataset.state = right ? 'right' : 'wrong';
      if (!typed) {
        chosen.closest('label').classList.add(right ? 'is-right' : 'is-wrong');
        question.querySelector('input[value="1"]').closest('label').classList.add('is-right');
      }
      for (const input of question.querySelectorAll('input')) input.disabled = true;
      question.querySelector('.quiz-verdict').textContent = right ? '✓ Correct.' : '✗ Not correct.';
      question.querySelector('.quiz-solution').hidden = right;
      question.querySelector('.quiz-feedback').hidden = false;
    }

    const total = questions.length;
    const score = questions.filter((q) => q.dataset.state === 'right').length;
    again.hidden = open === total;
    check.hidden = open === 0;
    if (open === total) {
      result.textContent = 'Answer at least one question first.';
    } else if (open) {
      result.textContent = `${score} correct so far. ${open} of ${total} not answered yet.`;
    } else {
      const percent = Math.round((score / total) * 100);
      result.textContent =
        `You have ${score} of ${total} correct (${percent}%). ` +
        (score / total >= PASS
          ? 'Well enough to go on.'
          : 'Read the parts that you missed again, then try once more.');
      again.focus();
    }
  });

  form.addEventListener('reset', () => {
    for (const question of questions) {
      delete question.dataset.state;
      for (const input of question.querySelectorAll('input')) input.disabled = false;
      for (const label of question.querySelectorAll('label')) label.classList.remove('is-right', 'is-wrong');
      question.querySelector('.quiz-feedback').hidden = true;
    }
    result.textContent = '';
    again.hidden = true;
    check.hidden = false;
    questions[0].querySelector('input').focus();
  });
}
