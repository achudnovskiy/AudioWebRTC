"""Give static framework objects unique names for dSYM generation."""

from pathlib import Path
import subprocess
import tempfile


SYMBOL_TABLES = {"__.SYMDEF", "__.SYMDEF SORTED", "__.SYMDEF_64", "__.SYMDEF_64 SORTED"}


def object_members(source):
    """Read the object ranges in a single-architecture Darwin archive."""
    end = source.seek(0, 2)
    source.seek(0)
    if source.read(8) != b"!<arch>\n":
        raise ValueError(f"Expected a BSD archive: {source.name}")

    while header := source.read(60):
        if len(header) != 60 or header[-2:] != b"`\n":
            raise ValueError(f"Invalid archive member header: {source.name}")
        size = int(header[48:58])
        next_header = source.tell() + size + size % 2
        name = header[:16].rstrip(b" ")
        if name.startswith(b"#1/"):
            name_size = int(name[3:])
            if not 0 < name_size <= size:
                raise ValueError(f"Invalid archive member name size: {source.name}")
            name = source.read(name_size).rstrip(b"\0")
            size -= name_size
        if size < 0 or next_header > end:
            raise ValueError(f"Invalid archive member size: {source.name}")

        name = name.decode()
        if name not in SYMBOL_TABLES:
            if not name.endswith(".o") or Path(name).name != name or "\n" in name:
                raise ValueError(f"Unexpected archive member {name!r}: {source.name}")
            yield name, source.tell(), size
        source.seek(next_header)


def write_objects(source, members, directory):
    # Reserve all original names so a rename cannot collide with a later member.
    reserved = {name.casefold() for name, _, _ in members}
    seen = set()
    names = []
    for index, (name, offset, size) in enumerate(members):
        if name.casefold() in seen:
            name = f"{index}-{name}"
            while name.casefold() in reserved:
                name = "_" + name
            reserved.add(name.casefold())
        seen.add(name.casefold())
        names.append(name)
        source.seek(offset)
        (directory / name).write_bytes(source.read(size))
    return names


def make_member_names_unique(archive):
    # Xcode can zero member timestamps when it stages a static framework.
    # Distinct names keep its dSYM tool from merging the debug-map entries.
    with archive.open("rb") as source:
        members = list(object_members(source))
        if not members:
            raise ValueError(f"Archive contains no objects: {archive}")
        if len({name.casefold() for name, _, _ in members}) == len(members):
            return

        with tempfile.TemporaryDirectory(dir=archive.parent) as temporary:
            directory = Path(temporary)
            names = write_objects(source, members, directory)
            filelist = directory / "objects.txt"
            filelist.write_text("\n".join(names) + "\n")
            rebuilt = directory / archive.name
            subprocess.run(
                ["xcrun", "libtool", "-static", "-D", "-a", "-no_warning_for_no_symbols",
                 "-filelist", filelist, "-o", rebuilt],
                cwd=directory, check=True,
            )
            with rebuilt.open("rb") as result:
                if [name for name, _, _ in object_members(result)] != names:
                    raise RuntimeError(f"Archive member names or order changed: {archive}")
            rebuilt.replace(archive)
