import asyncio
import tornado.web
import tornado.websocket
import tornado.escape
import json
import random
import datetime

matches = [
    {"id": "1", "p1": "Myuza", "p2": "Fan Zhendong", "score1": 0, "score2": 0, "sets1": 0, "sets2": 0,
     "status": "LIVE", "turn": "p1", "events": []},
    {"id": "2", "p1": "Wang Chuqin", "p2": "Tomokazu Harimoto", "score1": 8, "score2": 9, "sets1": 1, "sets2": 1,
     "status": "LIVE", "turn": "p2", "events": []},
    {"id": "3", "p1": "Timo Boll", "p2": "Dimitrij Ovtcharov", "score1": 11, "score2": 5, "sets1": 3, "sets2": 1,
     "status": "TERMINATO", "turn": None, "events": [{"time": "FT", "text": "Match Terminato 3-1", "icon": "🏁"}]},
    {"id": "4", "p1": "Hugo Calderano", "p2": "Truls Moregard", "score1": 0, "score2": 0, "sets1": 0, "sets2": 0,
     "status": "PROGRAMMATO", "turn": "p1", "events": []},
    {"id": "5", "p1": "Felix Lebrun", "p2": "Lin Yun-Ju", "score1": 4, "score2": 1, "sets1": 2, "sets2": 0,
     "status": "LIVE", "turn": "p1", "events": []}
]

clients = set()

def play_turn(match):
    # 50% di probabilità su chi fa punto
    point_winner = random.choice(["p1", "p2"])
    player_name = match["p1"] if point_winner == "p1" else match["p2"]

    # Aggiorna punteggio
    if point_winner == "p1":
        match["score1"] += 1
    else:
        match["score2"] += 1

    s1 = match["score1"]
    s2 = match["score2"]

    icon = "🏓"
    text = f"Punto per {player_name}"

    if random.random() > 0.8:
        icon = "🔥"
        text = f"Grande smash di {player_name}!"

    # Si vince se uno ha >= 11 punti e c'è una differenza di >= 2
    set_winner = None
    if (s1 >= 11 or s2 >= 11) and abs(s1 - s2) >= 2:
        if s1 > s2:
            set_winner = "p1"
            match["sets1"] += 1
        else:
            set_winner = "p2"
            match["sets2"] += 1

    if set_winner:
        winner_name = match["p1"] if set_winner == "p1" else match["p2"]
        icon = "🏆"
        text = f"SET per {winner_name} ({s1}-{s2})"

        # Reset punteggi per il prossimo set
        match["score1"] = 0
        match["score2"] = 0

        # Controllo vittoria partita
        if match["sets1"] >= 3 or match["sets2"] >= 3:
            match["status"] = "TERMINATO"
            text = f"PARTITA TERMINATA! Vince {winner_name}"
            icon = "🏁"

    elif s1 >= 10 and s2 >= 10:
        icon = "⚖️"
        text = f"Vantaggi! {s1}-{s2}"

    # Aggiungi evento alla lista
    now = datetime.datetime.now().strftime("%H:%M:%S")
    match["events"].insert(0, {"time": now, "text": text, "icon": icon})
    # Mantieni solo gli ultimi 15 eventi
    match["events"] = match["events"][:15]

    return match


class WSHandler(tornado.websocket.WebSocketHandler):
    def check_origin(self, origin):
        return True

    def open(self):
        clients.add(self)

    def on_close(self):
        clients.remove(self)

    @classmethod
    async def broadcast(cls, message):
        for client in clients:
            try:
                await client.write_message(message)
            except:
                pass


class MainHandler(tornado.web.RequestHandler):
    async def get(self):
        self.render("index.html", matches=matches)


class MatchHandler(tornado.web.RequestHandler):
    async def get(self, match_id):
        match = None
        for m in matches:
            if m["id"] == match_id:
                match = m
                break

        if not match:
            self.write("Match non trovato")
            return

        self.render("match.html", match=match)


async def simulation_loop():
    """Simula il gioco ogni 2 secondi"""
    while True:
        await asyncio.sleep(2)
        live_matches = [m for m in matches if m["status"] == "LIVE"]

        if live_matches:
            match_to_update = random.choice(live_matches)
            updated_match = play_turn(match_to_update)
            await WSHandler.broadcast(json.dumps(updated_match))

def make_app():
    return tornado.web.Application([
        (r"/", MainHandler),
        (r"/match/([0-9]+)", MatchHandler),
        (r"/ws", WSHandler),
    ], template_path="templates", static_path="static")

async def main():
    app = make_app()
    app.listen(8888)
    print("Server Ping Pong avviato su http://localhost:8888")
    asyncio.create_task(simulation_loop())
    await asyncio.Event().wait()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer arrestato.")