document.addEventListener('DOMContentLoaded', function() {

    /* ----- CONFIGURAZIONE URL DI DJANGO ----- */
    const URL_API_SIM_DISATTIVATE = '/api/sim-disattivate/';

    // Riferimenti agli elementi DOM (ID originali del tuo HTML)
    const filtroCodice = document.getElementById('filtro-codice');
    const filtroContratto = document.getElementById('filtro-contratto');
    const filtroTipoSim = document.getElementById('filtro-tipo-sim');
    const filtroDal = document.getElementById('filtro-dal');
    const filtroAl = document.getElementById('filtro-al');
    const btnCerca = document.getElementById('btn-cerca');
    const btnAzzera = document.getElementById('btn-azzera');
    const contatoreRisultati = document.getElementById('contatore-risultati');
    const tbody = document.getElementById('tabella-sim-body');
    const modalEl = document.getElementById('modalDettaglioSIM');

    // Cache locale per i filtri client-side
    let _tutteLeSIM = [];

    // Precompila il filtro contratto se presente nella query string
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.has('contratto')) {
        filtroContratto.value = urlParams.get('contratto');
    }

    // Caricamento iniziale
    caricaERicorda();

    /* ----- GESTIONE EVENTI SIDEBAR ----- */
    btnCerca.addEventListener('click', applicaFiltri);

    [filtroCodice, filtroContratto, filtroTipoSim, filtroDal, filtroAl].forEach(input => {
        input.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') applicaFiltri();
        });
    });

    btnAzzera.addEventListener('click', function() {
        filtroCodice.value = '';
        filtroContratto.value = '';
        filtroTipoSim.value = '';
        filtroDal.value = '';
        filtroAl.value = '';
        applicaFiltri();
    });

    /* ----- UTILITY ----- */
    function fmtData(iso) {
        if (!iso) return '—';
        const p = iso.split('-');
        return p.length === 3 ? `${p[2]}/${p[1]}/${p[0]}` : iso;
    }

    /* ----- CARICAMENTO DATI ----- */
    function caricaERicorda() {
        fetch(`${URL_API_SIM_DISATTIVATE}?action=list`)
            .then(res => res.json())
            .then(r => {
                if (!r.success) return;
                _tutteLeSIM = r.data;
                applicaFiltri();
            })
            .catch(() => {
                tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:red;">Errore di caricamento dei dati dal server.</td></tr>`;
            });
    }

    /* ----- FILTRI E RENDERING IDENTICO ALL'ORIGINALE ----- */
    function applicaFiltri() {
        const codice    = filtroCodice.value.trim().toLowerCase();
        const contratto = filtroContratto.value.trim().toLowerCase();
        const tipoSim   = filtroTipoSim.value;
        const dal       = filtroDal.value;
        const al        = filtroAl.value;

        let righe = _tutteLeSIM;
        if (codice)    righe = righe.filter(r => (r.codice || '').toLowerCase().includes(codice));
        if (contratto) righe = righe.filter(r => (r.eraAssociataA || '').toLowerCase().includes(contratto));
        if (tipoSim)   righe = righe.filter(r => r.tipoSIM === tipoSim);
        if (dal)       righe = righe.filter(r => r.dataDisattivazione >= dal);
        if (al)        righe = righe.filter(r => r.dataDisattivazione <= al);

        document.getElementById('contatore-risultati').textContent = righe.length;

        tbody.innerHTML = '';

        if (righe.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:20px;color:#999;">Nessuna SIM disattivata trovata.</td></tr>`;
            return;
        }

        // Struttura HTML delle righe ripristinata al 100% come nel tuo script iniziale
        righe.forEach(r => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="text-left"><code>${r.codice}</code></td>
                <td class="text-left"><strong>${r.eraAssociataA ?? '—'}</strong></td>
                <td class="text-left"><span class="badge">${r.tipoSIM}</span></td>
                <td class="text-left">${fmtData(r.dataAttivazione)}</td>
                <td class="text-left">${fmtData(r.dataDisattivazione)}</td>
                <td class="text-center">
                    <button class="btn-dettaglio" data-codice="${r.codice}">Apri</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        // Aggancio eventi ai bottoni con la classe corretta
        document.querySelectorAll('.btn-dettaglio').forEach(btn => {
            btn.addEventListener('click', function() {
                apriDettaglio(this.getAttribute('data-codice'));
            });
        });
    }

    /* ----- APERTURA MODAL DETTAGLIO ----- */
    function apriDettaglio(codice) {
        fetch(`${URL_API_SIM_DISATTIVATE}?action=get&codice=${encodeURIComponent(codice)}`)
            .then(res => res.json())
            .then(r => {
                if (!r.success) { alert('Impossibile caricare il dettaglio: ' + r.message); return; }
                const d = r.data;
                document.getElementById('d-codice').textContent = d.codice;
                document.getElementById('d-contratto').textContent = d.eraAssociataA ?? '—';
                document.getElementById('d-tipo-sim').textContent = d.tipoSIM;
                document.getElementById('d-data-att').textContent = fmtData(d.dataAttivazione);
                document.getElementById('d-data-disatt').textContent = fmtData(d.dataDisattivazione);
                
                // Apertura tramite istanza nativa Bootstrap 5 (come da HTML)
                const myModal = bootstrap.Modal.getOrCreateInstance(modalEl);
                myModal.show();
            })
            .catch(() => alert('Errore di rete nel caricamento del dettaglio.'));
    }
});