const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function createExample() {
  const elements = {
    '#budget': { value: '16.00' },
    '#preference': { checked: true },
    '#result-label': { textContent: '' },
    '#result-total': { textContent: '' },
    '#result-store': { textContent: '' },
    '#result-reason': { textContent: '' },
  };
  let submit;
  elements['#demo-form'] = {
    reportValidity: () => true,
    addEventListener: (name, handler) => { if (name === 'submit') submit = handler; },
  };
  const document = { querySelector: (selector) => elements[selector] };
  const source = fs.readFileSync(path.join(__dirname, '..', 'docs', 'script.js'), 'utf8');
  vm.runInNewContext(source, { document });
  return {
    run(budget, preference) {
      elements['#budget'].value = budget;
      elements['#preference'].checked = preference;
      submit({ preventDefault() {} });
      return {
        label: elements['#result-label'].textContent,
        total: elements['#result-total'].textContent,
        store: elements['#result-store'].textContent,
      };
    },
  };
}

test('preference only applies when the preferred plan fits the budget', () => {
  const example = createExample();
  assert.deepEqual(example.run('13.00', true), {
    label: 'PREFERENCE APPLIED', total: 'NZ$13.00', store: 'Corner Market',
  });
  assert.deepEqual(example.run('12.99', true), {
    label: 'LOWEST LISTED COST', total: 'NZ$11.50', store: 'Value Mart',
  });
});

test('disabling the preference and an insufficient budget are reflected in the result', () => {
  const example = createExample();
  assert.deepEqual(example.run('16.00', false), {
    label: 'LOWEST LISTED COST', total: 'NZ$11.50', store: 'Value Mart',
  });
  assert.deepEqual(example.run('11.49', true), {
    label: 'OVER BUDGET', total: 'NZ$11.50', store: 'Value Mart',
  });
});
