// Turns ```quiz code blocks in Markdown into an interactive quiz.
//
// ? Question text, with `code` allowed
// - A wrong choice
// + The right choice
// = An accepted typed answer (exact case, one per line)
// ~ An accepted typed answer (any case)
// ! The explanation that is shown after checking
//
// A question has either choices (- and +) or typed answers (= and ~).
import { satteri } from '@astrojs/markdown-satteri';

const escape = (s) =>
  s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const inline = (s) => escape(s).replace(/`([^`]+)`/g, '<code>$1</code>');

const hash = (s) => {
  let h = 2166136261;
  for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return h >>> 0;
};

export function parseQuiz(source) {
  const questions = [];
  for (const line of source.split('\n')) {
    if (!line.trim()) continue;
    const mark = line[0];
    const text = line.slice(2).trim();
    const q = questions.at(-1);
    if (line[1] !== ' ' || (mark !== '?' && !q)) throw new Error(`Bad quiz line: ${line}`);
    if (mark === '?') questions.push({ text, choices: [], answers: [], note: '' });
    else if (mark === '-' || mark === '+') q.choices.push({ text, right: mark === '+' });
    else if (mark === '=' || mark === '~') q.answers.push({ text, anyCase: mark === '~' });
    else if (mark === '!') q.note = text;
    else throw new Error(`Bad quiz line: ${line}`);
  }
  for (const q of questions) {
    const right = q.choices.filter((c) => c.right).length;
    const isChoice = q.choices.length > 1 && right === 1 && q.answers.length === 0;
    const isTyped = q.choices.length === 0 && q.answers.length > 0;
    if (!isChoice && !isTyped) throw new Error(`Quiz question needs one right choice or typed answers: ${q.text}`);
  }
  return questions;
}

export function renderQuiz(source) {
  const questions = parseQuiz(source);
  const id = `quiz-${hash(source).toString(36)}`;
  const items = questions.map((q, i) => {
    const name = `${id}-${i + 1}`;
    const answer = q.answers.length
      ? `<code>${escape(q.answers[0].text)}</code>`
      : inline(q.choices.find((c) => c.right).text);
    // A fixed order that does not depend on where the author put the right choice.
    const choices = [...q.choices].sort((a, b) => hash(q.text + a.text) - hash(q.text + b.text));
    const body = q.answers.length
      ? `<input type="text" name="${name}" aria-label="Your answer to question ${i + 1}" placeholder="Type your answer" autocomplete="off" autocorrect="off" autocapitalize="none" spellcheck="false" enterkeyhint="next" data-answers="${escape(JSON.stringify(q.answers))}">`
      : choices
          .map((c) => `<label><input type="radio" name="${name}" value="${c.right ? 1 : 0}"><span>${inline(c.text)}</span></label>`)
          .join('');
    return (
      `<fieldset class="quiz-question"><legend><span class="quiz-number">${i + 1}.</span> ${inline(q.text)}</legend>` +
      `<div class="quiz-body">${body}</div>` +
      `<div class="quiz-feedback" hidden><strong class="quiz-verdict"></strong> ` +
      `<span class="quiz-solution">Answer: ${answer}. </span>${inline(q.note)}</div></fieldset>`
    );
  });
  const solutions = questions
    .map((q) => `<li>${q.answers.length ? `<code>${escape(q.answers[0].text)}</code>` : inline(q.choices.find((c) => c.right).text)}. ${inline(q.note)}</li>`)
    .join('');
  return (
    `<form class="quiz not-content" id="${id}" novalidate>${items.join('')}` +
    `<div class="quiz-actions"><button type="submit">Check answers</button>` +
    `<button type="reset" hidden>Try again</button><p class="quiz-result" role="status"></p></div>` +
    `<noscript><details><summary>Answers</summary><ol>${solutions}</ol></details></noscript></form>`
  );
}

export default function quiz() {
  return {
    name: 'quiz',
    hooks: {
      'astro:config:setup'({ config, updateConfig, injectScript }) {
        const options = config.markdown?.processor?.options ?? {};
        updateConfig({
          markdown: {
            processor: satteri({
              ...options,
              mdastPlugins: [
                ...(options.mdastPlugins ?? []),
                {
                  name: 'quiz',
                  code(node) {
                    if (node.lang === 'quiz') return { type: 'html', value: renderQuiz(node.value) };
                  },
                },
              ],
            }),
          },
        });
        injectScript('page', `import '/src/quiz/client.js';`);
      },
    },
  };
}
