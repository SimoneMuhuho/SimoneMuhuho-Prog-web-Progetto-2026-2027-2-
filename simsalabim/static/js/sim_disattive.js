document.addEventListener('DOMContentLoaded', function() {

    /* ----- CONFIGURAZIONE URL DI DJANGO ----- */
    const URL_API_SIM_DISATTIVATE = '/api/sim-disattivate/';

    // Riferimenti agli elementi DOM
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
    if (urlParams.has('contratto') && filtroContratto) {
        filtroContratto.value = urlParams.get('contratto');
    }

    // Caricamento iniziale
    caricaERicorda();

    /* ----- GESTIONE EVENTI SIDEBAR ----- */
    if (btnCerca) btnCerca.addEventListener('click', applicaFiltri);

    [filtroCodice, filtroContratto, filtroTipoSim, filtroDal, filtroAl].forEach(input => {
        if (input) {
            input.addEventListener('keydown', function(e) {
                if (e.key === 'Enter') applicaFiltri();
            });
        }
    });

    if (btnAzzera) {
        btnAzzera.addEventListener('click', function() {
            if (filtroCodice) filtroCodice.value = '';
            if (filtroContratto) filtroContratto.value = '';
            if (filtroTipoSim) filtroTipoSim.value = '';
            if (filtroDal) filtroDal.value = '';
            if (filtroAl) filtroAl.value = '';
            applicaFiltri();
        });
    }

    /* ----- UTILITY ----- */
    function fmtData(iso) {
        if (!iso) return '—';
        const p = iso.split('-');
        return p.length === 3 ? `${p[2]}/${p[1]}/${p[0]}` : iso;
    }

    /* ----- CARICAMENTO DATI ----- */
    function caricaERicorda() {
        if (!tbody) return;
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:20px;color:#888;">Caricamento in corso...</td></tr>`;

        fetch(`${URL_API_SIM_DISATTIVATE}?action=list`)
            .then(res => res.json())
            .then(r => {
                if (!r.success) {
                    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:red;">Errore: ${r.message}</td></tr>`;
                    return;
                }
                _tutteLeSIM = r.data;
                applicaFiltri();
            })
            .catch(() => {
                tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:red;">Errore di caricamento dei dati dal server.</td></tr>`;
            });
    }

    /* ----- FILTRI E RENDERING ----- */
    function applicaFiltri() {
        if (!tbody) return;
        const codice    = filtroCodice ? filtroCodice.value.trim().toLowerCase() : '';
        const contratto = filtroContratto ? filtroContratto.value.trim().toLowerCase() : '';
        const tipoSim   = filtroTipoSim ? filtroTipoSim.value : '';
        const dal       = filtroDal ? filtroDal.value : '';
        const al        = filtroAl ? filtroAl.value : '';

        let righe = [..._tutteLeSIM];
        if (codice)    righe = righe.filter(r => (r.codice || '').toString().toLowerCase().includes(codice));
        if (contratto) righe = righe.filter(r => (r.eraAssociataA || '').toString().toLowerCase().includes(contratto));
        if (tipoSim)   righe = righe.filter(r => r.tipoSIM === tipoSim);
        if (dal)       righe = righe.filter(r => r.dataDisattivazione >= dal);
        if (al)        righe = righe.filter(r => r.dataDisattivazione <= al);

        if (contatoreRisultati) contatoreRisultati.textContent = righe.length;

        tbody.innerHTML = '';

        if (righe.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:20px;color:#999;">Nessuna SIM disattivata trovata.</td></tr>`;
            return;
        }

        righe.forEach(r => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="text-left">${r.codice}</td>
                <td class="text-left"><strong>
                    <a href="/contratti/?numero=${encodeURIComponent(r.eraAssociataA || '')}"
                       class="link-contratto"
                       title="Vai al contratto">
                       ${r.eraAssociataA || '—'}
                    </a>
                </strong></td>
                <td class="text-left"><span class="badge-tipo">${r.tipoSIM || '—'}</span></td>
                <td class="text-left">${fmtData(r.dataAttivazione)}</td>
                <td class="text-left">${fmtData(r.dataDisattivazione)}</td>
                <td class="text-center">
                    <button class="btn-dettaglio" data-codice="${r.codice}">Apri</button>
                </td>
            `;
            tbody.appendChild(tr);
        });

        // Aggancio eventi ai bottoni
        document.querySelectorAll('.btn-dettaglio').forEach(btn => {
            btn.addEventListener('click', function() {
                apriDettaglio(this.getAttribute('data-codice'));
            });
        });
    }

    /* ----- APERTURA MODAL DETTAGLIO (LETTURA IN MEMORIA LOCALE) ----- */
    function apriDettaglio(codice) {
        const d = _tutteLeSIM.find(s => String(s.codice) === String(codice));

        if (!d) {
            alert('Dati SIM non trovati.');
            return;
        }

        const setValore = (id, valore) => {
            const el = document.getElementById(id);
            if (el) el.value = valore;
        };

        setValore('d-codice', d.codice || '—');
        setValore('d-contratto', d.eraAssociataA || '—');
        setValore('d-tipo-sim', (d.tipoSIM || '—'));
        setValore('d-data-att', fmtData(d.dataAttivazione));
        setValore('d-data-disatt', fmtData(d.dataDisattivazione));

        if (modalEl) {
            const myModal = bootstrap.Modal.getOrCreateInstance(modalEl);
            myModal.show();
        }
    }
});