$(document).ready(function () {
    const API_URL = '/api/sim-non-attive/';
    let tutteLeSim = [];

    // 1. Carica l'elenco completo delle SIM all'avvio
    function caricaSim() {
        $('#tbl-body').html('<tr><td colspan="3" class="loading">Caricamento…</td></tr>');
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

    // 2. Disegna le righe della tabella dinamica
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
                    <td>${sim.codice}</td>
                    <td><span class="badge-tipo">${sim.tipoSIM}</span></td>
                    <td>
                        <button class="btn btn-outline btn-sm btn-dettaglio" data-codice="${sim.codice}">
                            Apri
                        </button>
                    </td>
                </tr>
            `;
            tbody.append(row);
        });

        $('#contatore-risultati').text(simList.length);
    }

    // 3. Gestione dei Filtri di Ricerca
    $('#btn-cerca').on('click', function () {
        const codiceFiltro = $('#search-codice').val().trim().toLowerCase();
        const tipoFiltro = $('#search-tipo-sim').val();

        const filtrate = tutteLeSim.filter(function (sim) {
            const matchCodice = sim.codice.toLowerCase().includes(codiceFiltro);
            const matchTipo = tipoFiltro === "" || sim.tipoSIM === tipoFiltro;
            return matchCodice && matchTipo;
        });

        renderTabella(filtrate);
    });

    // Reset dei Filtri
    $('#btn-reset').on('click', function () {
        $('#search-codice').val('');
        $('#search-tipo-sim').val('');
        renderTabella(tutteLeSim);
    });

    // 4. Apertura Modale Dettagli (Lettura dati JSON)
    $('#tbl-body').on('click', '.btn-dettaglio', function () {
        // .attr('data-codice') evita che i numeri lunghi vengano arrotondati da JavaScript
        const codice = $(this).attr('data-codice'); 
        
        $.ajax({
            url: API_URL,
            type: 'GET',
            data: { action: 'get', codice: codice },
            dataType: 'json',
            success: function (response) {
                if (response.success) {
                    // Popoliamo i campi HTML con i dati estratti dal JSON di Django
                    $('#d-codice').text(response.data.codice);
                    $('#d-tipo-sim').text(response.data.tipoSIM);
                    
                    // Mostriamo la modale impostando lo stile corretto
                    $('#modal-overlay').css('display', 'flex').show();
                } else {
                    alert("Impossibile recuperare i dettagli: " + response.message);
                }
            },
            error: function () {
                alert("Errore di rete durante il recupero dei dettagli.");
            }
        });
    });

    // 5. Chiusura della Modale
    function chiudiModale() {
        $('#modal-overlay').hide();
        $('#d-codice').text('—');
        $('#d-tipo-sim').text('—');
    }

    $('#modal-close-btn, #btn-chiudi, #modal-overlay').on('click', function (e) {
        // Chiude la modale solo se clicchi sui pulsanti o fuori dalla finestrella bianca
        if (e.target === this || this.id === 'modal-close-btn' || this.id === 'btn-chiudi') {
            chiudiModale();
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