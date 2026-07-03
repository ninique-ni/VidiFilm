document.addEventListener("DOMContentLoaded", function () {
    // 1. Previews Dinâmicos de Imagens
    function mapearPreview(inputId, imgId, containerId) {
        const input = document.getElementById(inputId);
        const img = document.getElementById(imgId);
        const container = document.getElementById(containerId);

        if (input && img && container) {
            input.addEventListener("change", function (e) {
                const arquivo = e.target.files[0];
                if (arquivo) {
                    const reader = new FileReader();
                    reader.onload = function () {
                        img.setAttribute("src", this.result);
                        container.classList.remove("hidden");
                    }
                    reader.readAsDataURL(arquivo);
                }
            });
        }
    }
    mapearPreview("input-imagem", "img-preview", "preview-container");
    mapearPreview("input-foto-perfil", "img-perfil-preview", "perfil-preview-container");

    // 2. Mecanismo de Chat (Polling Ativo)
    const chatContainer = document.getElementById("chat-box");
    if (chatContainer) {
        const destino = chatContainer.dataset.destinatario;
        
        function carregarMensagens() {
            fetch(`/chat/carregar/${destino}`)
                .then(res => res.json())
                .then(mensagens => {
                    chatContainer.innerHTML = "";
                    mensagens.forEach(msg => {
                        const div = document.createElement("div");
                        div.className = `p-2 my-1 rounded max-w-[80%] text-xs ${
                            msg.remetente === chatContainer.dataset.usuarioAtual 
                            ? "bg-indigo-600 ml-auto text-right text-white" 
                            : "bg-slate-700 text-slate-100"
                        }`;
                        div.innerHTML = `<p class="font-bold text-[10px] opacity-75">${msg.remetente} • ${msg.timestamp}</p><p class="mt-0.5">${msg.texto}</p>`;
                        chatContainer.appendChild(div);
                    });
                    chatContainer.scrollTop = chatContainer.scrollHeight;
                });
        }

        // Enviar mensagem sem recarregar a tela
        document.getElementById("btn-enviar-chat").addEventListener("click", function() {
            const input = document.getElementById("input-txt-chat");
            const texto = input.value.strip ? input.value.strip() : input.value;
            if(!texto) return;

            fetch("/chat/enviar", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({destinatario: destino, texto: texto})
            }).then(() => {
                input.value = "";
                carregarMensagens();
            });
        });

        // Atualiza o chat de 3 em 3 segundos sozinho
        carregarMensagens();
        setInterval(carregarMensagens, 3000);
    }
});