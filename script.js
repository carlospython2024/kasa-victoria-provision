// Referencias al DOM
const modal = document.getElementById('infoModal');
const contactForm = document.getElementById('contactForm');
const interestInput = document.getElementById('interest');

// Función para abrir el modal
function openModal(interest = '') {
    modal.style.display = 'block';
    // Bloquear scroll del body
    document.body.style.overflow = 'hidden';
    
    // Auto-llenar el campo de interés
    if (interest) {
        interestInput.value = interest;
    } else {
        interestInput.value = 'Consulta General';
    }
}

// Función para cerrar el modal
function closeModal() {
    modal.style.display = 'none';
    document.body.style.overflow = 'auto'; // Restaurar scroll
}

// Cerrar modal si se hace clic fuera del contenido
window.onclick = function(event) {
    if (event.target == modal) {
        closeModal();
    }
}

// Manejo del envío del formulario
contactForm.addEventListener('submit', function(event) {
    event.preventDefault();

    const submitBtn = contactForm.querySelector('button[type="submit"]');
    const originalBtnText = submitBtn.innerText;
    
    // Cambiar texto del botón para feedback visual
    submitBtn.innerText = 'Enviando...';
    submitBtn.disabled = true;

    // Recopilar datos (para EmailJS)
    const formData = {
        name: document.getElementById('name').value,
        phone: document.getElementById('phone').value,
        email: document.getElementById('email').value,
        city: document.getElementById('city').value,
        interest: document.getElementById('interest').value,
        message: document.getElementById('message').value,
    };

    // Simulación de envío a EmailJS (o envío real si se configura)
    // Para usar EmailJS real, descomenta la línea de abajo y configura tu Service ID y Template ID
    // emailjs.send('YOUR_SERVICE_ID', 'YOUR_TEMPLATE_ID', formData)
    
    // Promesa simulada para demostración
    new Promise((resolve) => setTimeout(resolve, 1500))
        .then(() => {
            alert(`¡Gracias ${formData.name}! Tu solicitud para "${formData.interest}" ha sido enviada con éxito. Nos pondremos en contacto contigo pronto.`);
            contactForm.reset();
            closeModal();
        })
        .catch((error) => {
            alert('Hubo un error al enviar tu solicitud. Por favor intenta nuevamente.');
            console.error('Error:', error);
        })
        .finally(() => {
            submitBtn.innerText = originalBtnText;
            submitBtn.disabled = false;
        });
});

// Smooth Scroll para enlaces de navegación
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        const targetId = this.getAttribute('href');
        const targetElement = document.querySelector(targetId);
        
        if (targetElement) {
            // Ajuste por el header fijo
            const headerOffset = 80;
            const elementPosition = targetElement.getBoundingClientRect().top;
            const offsetPosition = elementPosition + window.pageYOffset - headerOffset;
        
            window.scrollTo({
                top: offsetPosition,
                behavior: "smooth"
            });
        }
    });
});

