from datetime import date

class SpatialObject:
    def __init__(self, object_id, geometry):
        if not object_id:
            raise ValueError("id is required")
        if geometry is None or geometry.is_empty:
            raise ValueError("geometry is required")
        self._id = str(object_id)
        self._geometry = geometry

    @property
    def geometry(self):
        return self._geometry

    def distance_to(self, other):
        return self._geometry.distance(other.geometry)

    def contains(self, other):
        return other.geometry.within(self._geometry)

class Field(SpatialObject):
    def __init__(self, field_id, geometry, plant_date, simulated = False):
        super().__init__(field_id, geometry)
        if not isinstance(plant_date, date):
            raise ValueError("plant_date must be a date")
        self._plant_date = plant_date
        self._simulated = bool(simulated)
        self._traps = []

    @property
    def field_id(self):
        return self._id

    @property
    def plant_date(self):
        return self._plant_date

    @property
    def simulated(self):
        return self._simulated

    @property
    def area_ha(self):
        return self._geometry.area / 10_000

    def dap(self, on_date):
        return (on_date - self._plant_date).days

    def add_trap(self, trap):
        if trap.field_id != self._id:
            raise ValueError("trap belongs to another field")
        self._traps.append(trap)

    @property
    def traps(self):
        return list(self._traps)

    @property
    def baited_traps(self):
        return [t for t in self._traps if not t.is_control]

    def catch_rate(self, on_date):
        rates = []
        for trap in self.baited_traps:
            r = trap.catch_rate(on_date)
            if r is not None:
                rates.append(r)
        if not rates:
            return None
        return sum(rates) / len(rates)

class Inspection:
    def __init__(self, trap_id, on_date, moth_count):
        if not trap_id:
            raise ValueError("trap_id is required")
        if not isinstance(on_date, date):
            raise ValueError("on_date must be a date")
        if moth_count < 0:
            raise ValueError("moth_count cannot be negative")
        self._trap_id = str(trap_id)
        self._on_date = on_date
        self._moth_count = int(moth_count)

    @property
    def trap_id(self):
        return self._trap_id

    @property
    def on_date(self):
        return self._on_date

    @property
    def moth_count(self):
        return self._moth_count

    def catch_per_day(self, previous_date):
        days = (self._on_date - previous_date).days
        if days <= 0:
            raise ValueError(
                f"{self._trap_id}: count on {self._on_date} is not after "
                f"{previous_date} (duplicate or out-of-order row?)")
        return self._moth_count / days

class LureChange:
    def __init__(self, trap_id, on_date, lure):
        if not trap_id:
            raise ValueError("trap_id is required")
        if not isinstance(on_date, date):
            raise ValueError("on_date must be a date")
        if not lure:
            raise ValueError("lure is required")
        self._trap_id = str(trap_id)
        self._on_date = on_date
        self._lure = str(lure)

    @property
    def trap_id(self):
        return self._trap_id

    @property
    def on_date(self):
        return self._on_date

    @property
    def lure(self):
        return self._lure

    def age_on(self, check_date):
        days = (check_date - self._on_date).days
        if days < 0:
            raise ValueError("check_date is before the lure was installed")
        return days

class Trap(SpatialObject):
    def __init__(self, trap_id, geometry, field_id, lure, simulated=False):
        super().__init__(trap_id, geometry)
        if geometry.geom_type != "Point":
            raise ValueError("trap geometry must be a point")
        if not lure:
            raise ValueError("lure is required")
        self._field_id = str(field_id) if field_id else None
        self._lure = str(lure)
        self._simulated = bool(simulated)
        self._inspections = []
        self._lure_changes = []

    @property
    def trap_id(self):
        return self._id

    @property
    def field_id(self):
        return self._field_id

    @property
    def lure(self):
        return self._lure

    @property
    def simulated(self):
        return self._simulated

    @property
    def is_control(self):
        return "control" in self._lure.lower()

    def add_inspection(self, inspection):
        if inspection.trap_id != self._id:
            raise ValueError("inspection belongs to another trap")
        self._inspections.append(inspection)
        self._inspections.sort(key=lambda i: i.on_date)

    def add_lure_change(self, change):
        if change.trap_id != self._id:
            raise ValueError("lure change belongs to another trap")
        self._lure_changes.append(change)
        self._lure_changes.sort(key=lambda c: c.on_date)

    def daily_rates(self, on_date):
        rates = []
        if self._lure_changes:
            previous = self._lure_changes[0].on_date
        else:
            previous = None
        for insp in self._inspections:
            if insp.on_date > on_date:
                break
            if previous is not None:
                rates.append(insp.catch_per_day(previous))
            previous = insp.on_date
        return rates

    def catch_rate(self, on_date, last_n=2):
        rates = self.daily_rates(on_date)
        if not rates:
            return None
        recent = rates[-last_n:]
        return sum(recent) / len(recent)

    def lure_age(self, on_date):
        current = None
        for change in self._lure_changes:
            if change.on_date <= on_date:
                current = change
        if current is None:
            return None
        return current.age_on(on_date)
    