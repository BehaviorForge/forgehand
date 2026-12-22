"""Small OpenStep property-list reader for Xcode metadata. Never expand settings."""

import re

# Comments and quoted strings may contain plist delimiters and shell scripts.
TOKEN = re.compile(r'\s+|//[^\n]*|/\*(?s:.*?)\*/|"(?:[^"\\]|\\.)*"|[{}()=;,]|[\w.$/+\-<>]+')
TARGET_TYPES = {
    "application": "application", "app-extension": "app-extension",
    "bundle.unit-test": "unit-tests", "bundle.ui-testing": "ui-tests",
    "framework": "framework", "library.static": "static-library",
    "library.dynamic": "dynamic-library", "bundle": "bundle",
}


def _tokens(text):
    pos = 0
    while pos < len(text):
        match = TOKEN.match(text, pos)
        if not match:
            raise ValueError
        pos = match.end()
        token = match[0]
        if not token.isspace() and not token.startswith(("//", "/*")):
            yield token


def parse(text: str) -> dict:
    tokens = iter(_tokens(text))

    def scalar(token):
        if token.startswith('"'):
            return re.sub(r'\\(["\\])', r'\1', token[1:-1])
        if token in "{}()=;,":
            raise ValueError
        return token

    def expect(token):
        if next(tokens) != token:
            raise ValueError

    def value(token, depth=0):
        if depth > 48:
            raise ValueError
        if token == "{":
            obj = {}
            while (key := next(tokens)) != "}":
                expect("=")
                obj[scalar(key)] = value(next(tokens), depth + 1)
                expect(";")
            return obj
        if token == "(":
            items = []
            while (item := next(tokens)) != ")":
                items.append(value(item, depth + 1))
                sep = next(tokens)
                if sep == ")":
                    break
                if sep != ",":
                    raise ValueError
            return items
        return scalar(token)

    try:
        project = value(next(tokens))
    except StopIteration:
        raise ValueError from None
    if next(tokens, None) is not None or not isinstance(project, dict):
        raise ValueError
    return project


def label(value):
    if (isinstance(value, str) and 0 < len(value) <= 160 and value.isprintable()
            and not any(ch in value for ch in "/\\:$")):
        return value
    return None


def version(value):
    return value if isinstance(value, str) and re.fullmatch(r"[0-9]{1,3}(\.[0-9]{1,3}){0,2}", value) else None


def metadata(text: str, packages: bool) -> tuple[list, dict, list]:
    project = parse(text)
    objects = project["objects"]

    def resolve(key):
        obj = objects[key]
        if not isinstance(obj, dict):
            raise ValueError
        return obj

    def refs(obj, field, limit):
        ids = obj.get(field, [])
        if not isinstance(ids, list) or len(ids) > limit:
            raise ValueError
        return [resolve(key) for key in ids]

    root = resolve(project["rootObject"])
    if root.get("isa") != "PBXProject":
        raise ValueError
    result = []
    products = {}
    local = set()
    if packages:
        for ref in refs(root, "packageReferences", 512):
            if ref.get("isa") == "XCLocalSwiftPackageReference":
                path = ref.get("relativePath", "").rstrip("/")
                basename = label(path.rsplit("/", 1)[-1])
                if basename and basename not in (".", ".."):
                    local.add(basename)
    seen = set()
    for target in refs(root, "targets", 256):
        name = label(target.get("name"))
        if not name or name in seen:
            raise ValueError
        seen.add(name)
        product_type = target.get("productType", "").removeprefix("com.apple.product-type.")
        configs = []
        if "buildConfigurationList" in target:
            group = resolve(target["buildConfigurationList"])
            for config in refs(group, "buildConfigurations", 32):
                settings = config.get("buildSettings", {})
                configs.append({
                    "name": label(config.get("name")),
                    "ios": version(settings.get("IPHONEOS_DEPLOYMENT_TARGET")),
                    "swift": version(settings.get("SWIFT_VERSION")),
                })
        deps = set()
        for dep in refs(target, "dependencies", 256):
            if "target" in dep:
                other = label(resolve(dep["target"]).get("name"))
                if other:
                    deps.add(other)
        if packages:
            names = {product for item in refs(target, "packageProductDependencies", 256)
                     if (product := label(item.get("productName")))}
            if names:
                products[name] = sorted(names)
        result.append({"name": name, "type": TARGET_TYPES.get(product_type, "unknown"),
                       "configurations": configs, "depends_on": sorted(deps)})
    return result, products, sorted(local)
