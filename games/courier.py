from random import Random

from engine import Game


STATIONS = 'abcdefg'


class Courier(Game):
    title = 'Last Courier'
    teaser = 'Catch the next departure, deliver two parcels, and make the last train home.'
    goal = 'Deliver to the two current stops in order and return to A. All actions advance the clock one tick.'
    commands = 'radio STATION | board STATION | wait. Radio reveals that route\'s departure rule.'
    limit = 57

    def __init__(self, rng: Random):
        super().__init__(rng)
        self.station = 'a'
        self.orders = [*rng.sample(STATIONS[1:], 2), 'a']
        self.delivered = 0
        self.routes: dict[str, dict[str, tuple[int, int]]] = {station: {} for station in STATIONS}
        self.known: set[tuple[str, str]] = set()
        for index, station in enumerate(STATIONS):
            neighbours = [STATIONS[(index - 1) % len(STATIONS)], STATIONS[(index + 1) % len(STATIONS)]]
            shortcuts = sorted(set(STATIONS) - {station, *neighbours})
            neighbours.append(rng.choice(shortcuts))
            for destination in neighbours:
                period = rng.randint(2, 4)
                self.routes[station][destination] = period, rng.randrange(period)

    def view(self) -> str:
        connections = []
        for station, (period, phase) in sorted(self.routes[self.station].items()):
            if (self.station, station) not in self.known:
                detail = 'radio for schedule'
            else:
                wait = (phase - self.turn) % period
                detail = 'board now' if wait == 0 else f'next in {wait} ticks'
            connections.append(f'{station.upper()} ({detail})')
        itinerary = ' -> '.join(stop.upper() for stop in self.orders)
        return (
            f'Tick {self.turn} | At {self.station.upper()} | Stops {self.delivered}/3 | Itinerary: {itinerary}\n'
            f'Departures: {", ".join(connections)}'
        )

    def act(self, words: list[str]) -> str | None:
        match words:
            case ['wait']:
                return 'One tick passes.'
            case ['radio', station] if station in self.routes[self.station]:
                route = self.station, station
                if route in self.known:
                    return None
                self.known.add(route)
                period, phase = self.routes[self.station][station]
                return f'Train to {station.upper()} departs when tick modulo {period} equals {phase}.'
            case ['board', station] if station in self.routes[self.station]:
                period, phase = self.routes[self.station][station]
                if self.turn % period != phase:
                    return f'The train to {station.upper()} is away from the platform.'
                self.station = station
                if station != self.orders[self.delivered]:
                    return f'Arrived at {station.upper()}.'
                self.delivered += 1
                if self.delivered == len(self.orders):
                    self.won = True
                    return 'Both parcels delivered and safely back at A.'
                return f'Parcel {self.delivered}/2 delivered at {station.upper()}.'
        return None
