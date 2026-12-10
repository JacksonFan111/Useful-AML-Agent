const form = document.querySelector('#demo-form');
const budget = document.querySelector('#budget');
const preference = document.querySelector('#preference');

form.addEventListener('submit', (event) => {
  event.preventDefault();
  if (!form.reportValidity()) return;

  const budgetCents = Math.round(Number(budget.value) * 100);
  const usePreference = preference.checked && budgetCents >= 1300;
  const total = usePreference ? 1300 : 1150;
  const overBudget = total > budgetCents;
  document.querySelector('#result-label').textContent = overBudget
    ? 'OVER BUDGET'
    : usePreference ? 'PREFERENCE APPLIED' : 'LOWEST LISTED COST';
  document.querySelector('#result-total').textContent = `NZ$${(total / 100).toFixed(2)}`;
  document.querySelector('#result-store').textContent = usePreference ? 'Corner Market' : 'Value Mart';
  document.querySelector('#result-reason').textContent = overBudget
    ? 'Even the lowest listed total exceeds this budget.'
    : usePreference
      ? 'Within budget and NZ$1.50 above the lowest listed total.'
      : preference.checked
        ? 'The preferred shop exceeds your budget, so the lower-cost plan is selected.'
        : 'No preference applied; the lowest listed total is selected.';
});
