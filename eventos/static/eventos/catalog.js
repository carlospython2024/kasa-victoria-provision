const cartForms = [...document.querySelectorAll('[data-cart-form]')];
const cartCount = document.querySelector('[data-cart-count]');
let addingProduct = false;

for (const form of cartForms) {
  const quantity = form.elements.quantity;
  const feedback = form.querySelector('.shop-feedback');
  const steps = [...form.querySelectorAll('[data-step]')];

  function updateSteps() {
    steps[0].disabled = quantity.valueAsNumber <= Number(quantity.min);
    steps[1].disabled = quantity.valueAsNumber >= Number(quantity.max);
  }

  for (const button of steps) {
    button.hidden = false;
    button.addEventListener('click', () => {
      if (!quantity.validity.valid) quantity.value = quantity.min;
      else quantity.stepUp(Number(button.dataset.step));
      updateSteps();
    });
  }
  quantity.addEventListener('input', updateSteps);
  updateSteps();

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (addingProduct) return;
    addingProduct = true;
    const data = new FormData(form);
    const submitButtons = cartForms.map(item => item.querySelector('[type="submit"]'));
    submitButtons.forEach(button => { button.disabled = true; });
    feedback.textContent = 'Agregando…';
    try {
      const response = await fetch(form.action, {
        method: 'POST',
        headers: { Accept: 'application/json' },
        body: data,
      });
      const result = await response.json();
      cartCount.textContent = result.count;
      feedback.textContent = result.message;
    } catch {
      feedback.textContent = 'No pudimos confirmar el cambio. Revisa el carrito.';
    } finally {
      addingProduct = false;
      submitButtons.forEach(button => { button.disabled = false; });
    }
  });
}
