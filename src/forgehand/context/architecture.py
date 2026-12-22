"""Build a project-scoped adjacency list from declared relationships only."""

from collections import defaultdict


def build(report: dict, references: dict) -> dict:
    nodes = {}
    by_name = defaultdict(list)

    def add(key, kind):
        nodes[key] = {"type": kind, "links": {}}
        return nodes[key]["links"]

    def link(source, relation, dest):
        source.setdefault(relation, []).append(dest)

    for project, targets in report["modules"].items():
        project_links = add(project, "project")
        for target in targets:
            name = target["name"]
            key = f"{project}/{name}"
            by_name[name].append(key)
            link(project_links, "contains", key)
            add(key, target["type"])
        for name in report["local_packages"][project]:
            key = f"local:{project}/{name}"
            add(key, "local-package")
            link(project_links, "references", key)

    for project, targets in report["modules"].items():
        for target in targets:
            name = target["name"]
            links = nodes[f"{project}/{name}"]["links"]
            for dep in target["depends_on"]:
                dest = f"{project}/{dep}"
                if dest in nodes:
                    link(links, "depends_on", dest)
                else:
                    link(links, "unresolved", dep)
            for product in report["package_products"][project].get(name, []):
                dest = f"product:{project}/{product}"
                add(dest, "package-product")
                link(links, "uses", dest)

    for file in report["test_plans"]:
        add(file, "test-plan")
    for file in report["schemes"]:
        add(file, "scheme")

    for file, refs in references.items():
        links = nodes[file]["links"]
        for relation, name, scope in refs:
            if relation == "plan":
                dest = name if scope == "" and name in report["test_plans"] else None
            elif scope:
                key = f"{scope}/{name}"
                dest = key if key in by_name[name] else None
            else:
                matches = by_name[name]
                dest = matches[0] if len(matches) == 1 else None
            if dest:
                link(links, relation, dest)
            else:
                link(links, "unresolved", f"{relation} {name}")

    for node in nodes.values():
        for relation, values in node["links"].items():
            node["links"][relation] = sorted(set(values))
    return nodes


def lines(nodes):
    if not nodes:
        yield "No supported target, scheme or test plan declarations detected."
    for name, node in nodes.items():
        yield f"{name} ({node['type']})"
        for relation, destinations in node["links"].items():
            yield f"  {relation} -> {', '.join(destinations)}"
