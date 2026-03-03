# Draagkracht Afspraken App

Maandelijkse kostenverevening tussen 2 personen op basis van draagkracht (inkomensverhouding).

## Snel starten (Windows laptop)

```bash
python -m venv venv
source venv/Scripts/activate   # Git Bash
# of: venv\Scripts\activate     # PowerShell / CMD

pip install -r requirements.txt
python run.py
```

Open: http://127.0.0.1:8000

## Eerste gebruik

1. Ga naar **Instellingen** en pas de namen van Persoon A en Persoon B aan.
2. Ga naar **Categorieën** en maak categorieën aan (bijv. Huren, Boodschappen).
3. Ga naar **Templates** en maak terugkerende kostenregels aan.
4. Ga naar **Periode** – de app vraagt om salarissen en maakt de periode aan.
5. Vul per regel de betaler in.
6. Bekijk het **Saldo** via de knop op de periode pagina.

## Deployment op Raspberry Pi

```bash
# Kopieer bestanden naar Pi
scp -r . pi@raspberrypi.local:/home/pi/draagkracht

# Op de Pi:
cd /home/pi/draagkracht
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Systemd service installeren
sudo cp draagkracht.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable draagkracht
sudo systemctl start draagkracht

# Status bekijken
sudo journalctl -u draagkracht -f
```

Bereikbaar via: `http://<pi-ip-adres>:8000`

## Backup & Herstel

Via de **Backup** pagina in de app kun je een JSON-backup downloaden en importeren.

## Periode definitie

Een periode loopt van de **25e** van de maand t/m de **24e** van de volgende maand.
