"""Resolve protected suite aliases to stable mailbox addresses."""

from assignments import SLUG, matches, valid_address
from qualify import require


class RoutingError(ValueError):
    """The requested address cannot be delivered in this suite."""


def local_address(suite_id, address):
    if not isinstance(address, str):
        raise RoutingError("invalid recipient address")
    prefix, _, local = address.partition("/")
    if prefix in ("agent", "alias"):
        return address
    if prefix == suite_id and local:
        return local
    raise RoutingError("wrong-suite recipient")


def routes(grant):
    aliases = grant.get("aliases", {})
    agents, operators = grant.get("agents", {}), grant["operators"]
    require(isinstance(aliases, dict), "invalid alias registry")
    targets = {}
    for name, target in aliases.items():
        require(valid_address(name) or matches(rf"alias/{SLUG}", name), "invalid alias address")
        require(name not in agents and name not in operators, "alias collides with a registered identity")
        targets[name] = local_address(grant["suiteId"], target)

    canonical = {}
    for name in targets:
        path = set()
        destination = name
        while destination in targets and destination not in canonical:
            require(destination not in path, "alias cycle")
            path.add(destination)
            destination = targets[destination]
        destination = canonical.get(destination, destination)
        require(valid_address(destination) and destination in agents and destination in operators,
                "alias target is not a registered mailbox")
        canonical.update(dict.fromkeys(path, destination))
    return canonical


def recipient(grant, retired, address):
    local = local_address(grant["suiteId"], address)
    canonical = routes(grant).get(local, local)
    if local in retired or canonical in retired:
        raise RoutingError("retired recipient")
    if not valid_address(canonical) or canonical not in grant.get("agents", {}) or canonical not in grant["operators"]:
        raise RoutingError("unknown or unregistered recipient")
    return canonical


def rebind(grant, successor, retired):
    previous, current = routes(grant), routes(successor)
    removed = (grant["operators"].keys() - successor["operators"].keys()) | (previous.keys() - current.keys())
    reserved = set(retired) | removed
    registered = successor["operators"].keys() | successor.get("agents", {}).keys()
    require(not reserved & (registered | current.keys()), "retired address cannot be registered")
    require(all(previous[name] == current[name] for name in previous.keys() & current.keys()),
            "alias cannot be rebound to a different mailbox")
    return sorted(reserved)
