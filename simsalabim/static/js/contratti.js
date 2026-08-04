document.addEventListener('DOMContentLoaded', function() {

    /* ----- CONFIGURAZIONE URL DI DJANGO ----- */
    const URL_API_CONTRATTI = '/api/contratti/'; 
    const URL_ATTIVA_SIM = '/api/contratti/attiva/';
    const URL_SIM_DISATTIVATE = '/sim-disattivate/';
    const URL_SIM_ATTIVA = '/sim-attive/'; // <-- AGGIUNTO URL SIM ATTIVE

    // Riferimenti agli elementi DOM originali
    const filtroNumero = document.getElementById('filtro-numero');
    const filtroTipo = document.getElementById('filtro-tipo');
    const filtroDal = document.getElementById('filtro-dal');
    const filtroAl = document.getElementById('filtro-al');
    const btnCerca = document.getElementById('btn-cerca');
    const btnAzzera = document.getElementById('btn-azzera');
    const contatoreRisultati = document.getElementById('contatore-risultati');
    const tbody = document.getElementById('tabella-contratti-body');
    const formAttivaSim = document.getElementById('form-attiva-sim');

    // Cache locale per la ricerca istantanea
    let _tuttiIContratti = [];

    // Controlla query string (?numero=...)
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.has('numero') && filtroNumero) {
        filtroNumero.value = urlParams.get('numero');
    }

    // Caricamento iniziale
    caricaContratti();

    /* ----- GESTIONE EVENTI SIDEBAR ----- */
    if (btnCerca) btnCerca.addEventListener('click', applicaFiltri);

    [filtroNumero, filtroTipo, filtroDal, filtroAl].forEach(input => {
        if (input) {
            input.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') applicaFiltri();
            });
        }
    });

    if (btnAzzera) {
        btnAzzera.addEventListener('click', function() {
            if (filtroNumero) filtroNumero.value = '';
            if (filtroTipo) filtroTipo.value = '';
            if (filtroDal) filtroDal.value = '';
            if (filtroAl) filtroAl.value = '';
            applicaFiltri();
        });
    }

    /* ----- CARICAMENTO E FILTRI ----- */
    function caricaContratti() {
        if (!tbody) return;
        tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; padding: 30px; color: #888;">Caricamento contratti in corso...</td></tr>`;
        
        fetch(`${URL_API_CONTRATTI}?action=list`)
            .then(response => response.json())
            .then(res => {
                if (!res.success) {
                    tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; color: red; padding: 20px;">Errore: ${res.message}</td></tr>`;
                    return;
                }
                _tuttiIContratti = res.data;
                applicaFiltri();
            })
            .catch(() => {
                tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; color: red; padding: 20px;">Errore di caricamento dei dati dal server.</td></tr>`;
            });
    }

    function applicaFiltri() {
        if (!tbody) return;
        const numero = filtroNumero ? filtroNumero.value.trim().toLowerCase() : '';
        const tipo = filtroTipo ? filtroTipo.value : '';
        const dal = filtroDal ? filtroDal.value : '';
        const al = filtroAl ? filtroAl.value : '';

        let contrattiFiltrati = [..._tuttiIContratti];

        if (numero) contrattiFiltrati = contrattiFiltrati.filter(c => (c.numero || '').toString().toLowerCase().includes(numero));
        if (tipo) contrattiFiltrati = contrattiFiltrati.filter(c => c.tipo === tipo);
        if (dal) contrattiFiltrati = contrattiFiltrati.filter(c => c.dataAttivazione >= dal);
        if (al) contrattiFiltrati = contrattiFiltrati.filter(c => c.dataAttivazione <= al);

        if (contatoreRisultati) contatoreRisultati.textContent = contrattiFiltrati.length;
        renderTabella(contrattiFiltrati);
    }

    /* ----- RENDERING TABELLA ----- */
    function renderTabella(contratti) {
        tbody.innerHTML = '';

        if (contratti.length === 0) {
            tbody.innerHTML = `<tr><td colspan="9" style="text-align: center; padding: 20px; color: #999;">Nessun contratto corrisponde ai filtri selezionati.</td></tr>`;
            return;
        }

        contratti.forEach(c => {
            const minutiDisplay = c.tipo === 'consumo' ? c.minutiResidui : '—';
            const creditoDisplay = c.tipo === 'ricarica' ? `${parseFloat(c.creditoResiduo).toFixed(2)} €` : '—';

            let dataFormatted = c.dataAttivazione || '—';
            if (c.dataAttivazione && c.dataAttivazione.includes('-')) {
                const parti = c.dataAttivazione.split('-');
                if (parti.length === 3) dataFormatted = `${parti[2]}/${parti[1]}/${parti[0]}`;
            }

            let simBadge;
            if (c.simAttiva) {
                // MODIFICA FONDAMENTALE: Genera il link <a> che passa ?codice=<CODICE_SIM>
                simBadge = `<a href="${URL_SIM_ATTIVA}?codice=${encodeURIComponent(c.simAttiva)}" class="link-sim-attiva">${c.simAttiva}</a>`;
            } else if (parseInt(c.numDisattive) > 0) {
                simBadge = `<a href="${URL_SIM_DISATTIVATE}?contratto=${encodeURIComponent(c.numero)}" class="link-sim-disattivata">Sim Disattivate</a>`;
            } else {
                simBadge = `<span class="link-sim-non-attiva">Nessuna</span>`;
            }

            const btnAttiva = c.simAttiva
                ? `<button class="btn-attiva-sim" disabled title="Il contratto ha già una SIM attiva">Attiva</button>`
                : `<button class="btn-attiva-sim btn-attiva-trigger" data-numero="${c.numero}">Attiva</button>`;

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="text-left"><strong>${c.numero}</strong></td>
                <td class="text-left">${dataFormatted}</td>
                <td class="text-left"><span class="badge badge-${c.tipo}">${c.tipo}</span></td>
                <td class="text-right">${minutiDisplay}</td>
                <td class="text-right">${creditoDisplay}</td>
                <td class="text-right">${c.numTelefonate}</td>
                <td class="text-center">${simBadge}</td>
                <td class="text-center">${btnAttiva}</td>
                <td class="text-center">—</td>
            `;
            tbody.appendChild(tr);
        });

        agganciaEventiDinamici();
    }

    function agganciaEventiDinamici() {
        document.querySelectorAll('.btn-attiva-trigger').forEach(btn => {
            btn.addEventListener('click', function() {
                const num = this.getAttribute('data-numero');
                const modalNumInput = document.getElementById('modal-numero-contratto');
                const modalNumDisplay = document.getElementById('modal-numero-display');
                
                if (modalNumInput) modalNumInput.value = num;
                if (modalNumDisplay) modalNumDisplay.textContent = num;
                
                const modalEl = document.getElementById('modalAttivaSIM');
                if (modalEl && typeof bootstrap !== 'undefined') {
                    const myModal = bootstrap.Modal.getOrCreateInstance(modalEl);
                    myModal.show();
                }
            });
        });
    }

    /* ----- SUBMIT ATTIVAZIONE SIM ----- */
    if (formAttivaSim) {
        formAttivaSim.addEventListener('submit', function(e) {
            e.preventDefault();
            const formData = new FormData(this);
            const modalNumInput = document.getElementById('modal-numero-contratto');
            const numeroContratto = modalNumInput ? modalNumInput.value : '';

            fetch(URL_ATTIVA_SIM, {
                method: 'POST',
                body: formData,
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    const modalEl = document.getElementById('modalAttivaSIM');
                    if (modalEl && typeof bootstrap !== 'undefined') {
                        const instance = bootstrap.Modal.getInstance(modalEl);
                        if (instance) instance.hide();
                    }

                    const contratto = _tuttiIContratti.find(c => c.numero === numeroContratto);
                    if (contratto) {
                        contratto.simAttiva = data.codice || 'ATTIVA';
                    }
                    applicaFiltri();
                } else {
                    alert("Errore: " + data.message);
                }
            })
            .catch(() => alert("Errore di rete durante l'attivazione della SIM."));
        });
    }
});