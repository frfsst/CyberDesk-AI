# CyberDesk

Applicazione da terminale progettata per la consultazione di alert e la gestione di incidenti all'interno di un SOC simulato, utilizzando esclusivamente dati sintetici.

Il client Python, denominato `cli.py`, opera come coordinatore delle richieste, comunicando con il server MCP tramite flussi standard di input e output. Il server è responsabile della lettura e dell'aggiornamento dei dati archiviati in un database SQLite. Per quanto riguarda le domande a carattere libero, `models.py` facilita il collegamento tra il client e Gemma attraverso l'uso di llama.cpp. Inoltre, il client si occupa direttamente della gestione degli elenchi riconosciuti e dei comandi relativi alle modifiche.

## Installazione su macOS

Per poter utilizzare l'applicazione, è necessario avere installati Python nella versione 3.14, SQLite nella versione 3.35 o successiva (già incluso in Python) e, per abilitare la sessione interattiva, anche llama.cpp e Gemma. Se il pacchetto [Homebrew](https://brew.sh/it/) è già presente sul sistema, è possibile eseguire i seguenti comandi una sola volta nel Terminale, all'interno della cartella estratta o clonato.

```sh
brew install python@3.14 llama.cpp
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Per verificare che l'installazione sia andata a buon fine, senza dover scaricare il modello, eseguire il comando `.venv/bin/python cli.py "Elenca alert"`. L’archivio iniziale è composto da 110 alert da gestire, visualizzabili dieci per pagina. In modalità Demo, l'esecuzione del comando `.venv/bin/python cli.py "Analizza alert 4"` comporta la realizzazione di due letture consecutive dei dati MCP.

## Avvio utilizzando Gemma

Per iniziare, è necessario scaricare il file [Gemma 4 E4B Q4_0](https://huggingface.co/ggml-org/gemma-4-E4B-it-GGUF/resolve/main/gemma-4-E4B-it-Q4_0.gguf) e archiviare il file `gemma-4-E4B-it-Q4_0.gguf` nella directory di `avvia.py`. Qualora si desideri memorizzare il modello in un percorso diverso, sarà necessario eseguire il comando `export DESK_GGUF="/percorso/modello.gguf"` all'interno dello stesso terminale.

```sh
.venv/bin/python avvia.py
```

Dopo aver completato l'installazione su macOS, si ha anche la possibilità di utilizzare il file `Avvia.command` per lanciare l'applicazione. Nel caso in cui l'avvio incontri problematiche, è opportuno verificare il percorso specificato, la disponibilità della porta 18261 e consultare il file `llama.log` per ulteriori indicazioni. Se il problema persiste, potrebbe essere necessario specificare esplicitamente l'eseguibile utilizzando il comando `export LLAMA_SERVER="/percorso/llama-server"`.

Qualora si verifichi l'errore `ReadTimeout` nel file `desk.jsonl`, si consiglia di riprovare con un carico di lavoro ridotto. Il lanciatore, infatti, utilizza quattro thread della CPU e attende fino a un massimo di 240 secondi per una lettura tramite protocollo HTTP.

## Modello alternativo attraverso API

È essenziale disporre di Python e delle dipendenze necessarie per il progetto. È raccomandato selezionare un servizio che supporti le funzionalità di Chat Completions e gestisca risposte in formato JSON (`json_object`). Sostituire l'URL e il nome del modello con quelli specificati dal fornitore. Nella shell zsh o Bash, inserire la chiave quando viene richiesto e confermare con Invio. Si precisa che la chiave rimarrà nascosta durante l'inserimento.

```sh
export DESK_URL="https://api.example.org/v1/chat/completions"
export DESK_MODEL="nome-modello"
printf 'Chiave API: '
read -rs DESK_KEY
export DESK_KEY
printf '\n'
.venv/bin/python cli.py --chat "Qual è la criticità dell'asset 3?"
unset DESK_KEY DESK_MODEL DESK_URL
```

Per accedere all'API, si utilizzi direttamente il comando `cli.py --chat`. D'altra parte, `avvia.py` permette di selezionare Gemma locale. Attraverso questa procedura, il fornitore riceverà le domande, il catalogo e i risultati delle letture effettuate, e potrà eventualmente applicare dei costi. È importante limitarsi all'utilizzo di dati sintetici.

## Esempi

Si prega di inserire le richieste singolarmente, one at a time, dopo il prompt designato `Domanda >`. Ogni singola richiesta agisce in modo indipendente.

- `Quale servizio è coinvolto nell'alert 4 e qual è la sua criticità?`
- `Elenca alert di gravità alta`
- `Apri incidente per alert 44`
- `Quali incidenti sono attualmente aperti?`
- `Chiudi incidente 41` (utilizzare l'ID ricevuto in seguito all'apertura)
- `Chiudi alert 1 per falso positivo`

Per apportare modifiche ai dati, si consiglia di seguire la sintassi illustrata negli esempi, verificando il comando e l'ID fornito; quindi, si dovrà rispondere `si` o `no` in base alle richieste del sistema. Per completare la sessione e uscire, è sufficiente premere Invio su una riga vuota.

## Dati locali

Alla richiesta iniziale, il server procederà a creare il file `soc.sqlite` utilizzando gli schemi contenuti in `database/schema.sql` e `database/seed.sql`, i quali forniranno 30 sistemi, 150 alert e 40 incidenti. Si fa notare che le modifiche apportate saranno salvate. Per ripartire senza perdere informazioni già esistenti, sarà necessario eseguire il comando `DESK_DB=nuovo.sqlite .venv/bin/python avvia.py`, sostituendo "nuovo.sqlite" con un nome a scelta. Il registro `desk.jsonl` conterrà anche le domande effettuate. Si raccomanda di evitare l'uso di dati reali o sensibili.