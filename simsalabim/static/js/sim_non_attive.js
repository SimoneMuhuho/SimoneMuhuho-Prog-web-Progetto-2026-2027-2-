$(document).ready(function () {
    const API_URL = '/api/sim-non-attive/';
    let tutteLeSim = [];

    // Riferimento all'elemento DOM per Bootstrap 5
    const modalEl = document.getElementById('modalDettaglioSIM');

    // Carica elenco completo delle SIM all'avvio
    function caricaSim() {
        $('#tbl-body').html('<tr><td colspan="3" class="loading">Caricamento SIM Non attive in corso...</td></tr>');
        $.ajax({
            url: API_URL,
            type: 'GET',
            data: { action: 'list' },
            dataType: 'json',
            success: function (response) {
                if (response.success) {
                    tutteLeSim = response.data;
                    renderTabella(tutteLeSim);
                } else {
                    mostraMessaggio('Errore nel caricamento: ' + response.message, 'error');
                }
            },
            error: function () {
                mostraMessaggio('Errore di connessione al server.', 'error');
            }
        });
    }

    // Disegna righe della tabella dinamica
    function renderTabella(simList) {
        const tbody = $('#tbl-body');
        tbody.empty();

        if (simList.length === 0) {
            tbody.html('<tr><td colspan="3" class="text-center">Nessuna SIM trovata.</td></tr>');
            $('#contatore-risultati').text(0);
            return;
        }

        simList.forEach(function (sim) {
            const row = `
                <tr>
                    <td class="text-left">${sim.codice}</td>
                    <td class="text-left"><span class="badge-tipo">${(sim.tipoSIM || '—')}</span></td>
                    <td class="text-center">
                        <button class="btn-dettaglio" data-codice="${sim.codice}" title="Visualizza dettaglio">
                            Apri
                        </button>
                    </td>
                </tr>
            `;
            tbody.append(row);
        });

        $('#contatore-risultati').text(simList.length);
    }

    // Gestione Filtri di Ricerca
    $('#btn-cerca').on('click', function () {
        const codiceFiltro = $('#search-codice').val().trim().toLowerCase();
        const tipoFiltro = $('#search-tipo-sim').val();

        const filtrate = tutteLeSim.filter(function (sim) {
            const matchCodice = (sim.codice || '').toString().toLowerCase().includes(codiceFiltro);
            const matchTipo = tipoFiltro === "" || sim.tipoSIM === tipoFiltro;
            return matchCodice && matchTipo;
        });

        renderTabella(filtrate);
    });

    // Reset Filtri
    $('#btn-reset').on('click', function () {
        $('#search-codice').val('');
        $('#search-tipo-sim').val('');
        renderTabella(tutteLeSim);
    });

    // Evento invio tramite tasto Enter nei filtri
    $('#search-codice, #search-tipo-sim').on('keydown', function (e) {
        if (e.key === 'Enter') $('#btn-cerca').click();
    });

    // Apertura Modale Dettagli (Lettura immediata da memoria locale)
    $('#tbl-body').on('click', '.btn-dettaglio', function () {
        const codice = $(this).attr('data-codice');
        const d = tutteLeSim.find(s => String(s.codice) === String(codice));

        if (!d) {
            alert("Dati SIM non trovati.");
            return;
        }

        // Popola campi input readonly
        $('#d-codice').val(d.codice || '—');
        $('#d-tipo-sim').val((d.tipoSIM || '—'));

        // Apertura tramite API nativa Bootstrap 5
        if (modalEl) {
            const myModal = bootstrap.Modal.getOrCreateInstance(modalEl);
            myModal.show();
        }
    });

    // Gestione Box Messaggi di errore/successo
    function mostraMessaggio(testo, tipo) {
        const box = $('#msg-box');
        box.removeClass('msg-success msg-error').addClass(tipo === 'error' ? 'msg-error' : 'msg-success');
        box.text(testo).show();
    }

    // Esecuzione al caricamento della pagina
    caricaSim();
});