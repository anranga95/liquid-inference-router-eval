const byId = id => document.getElementById(id);
const attempts = [...document.querySelectorAll('#attempts tbody tr')];
const selects = ['policy', 'tests', 'kind', 'difficulty'];

function filterAttempts() {
  const query = byId('query').value.trim().toLowerCase();
  let visible = 0;
  let solves = 0;
  let spend = 0;
  let unsettled = false;
  for (const row of attempts) {
    const matches = selects.every(key => !byId(key).value || byId(key).value === row.dataset[key]);
    row.hidden = !matches || !row.textContent.toLowerCase().includes(query);
    if (row.hidden) continue;
    visible++;
    if (row.dataset.cost === '') unsettled = true;
    else spend += Number(row.dataset.cost);
    if (row.dataset.tests === 'Passed') solves++;
  }
  const perSolve = unsettled ? 'unsettled' : solves ? '$' + (spend / solves).toFixed(6) : 'undefined';
  byId('count').textContent = visible + ' of ' + attempts.length + ' requests · ' +
    solves + ' solved · ' + perSolve + ' per solve';
  byId('empty').hidden = visible !== 0;
}
document.querySelector('nav').addEventListener('input', filterAttempts);
byId('clear').addEventListener('click', () => {
  for (const control of document.querySelectorAll('nav input, nav select')) control.value = '';
  filterAttempts();
});
filterAttempts();
