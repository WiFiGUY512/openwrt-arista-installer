"""Checks for the "which build?" question (stable / latest / a build number).  No AP, no network.

    python test-build-question.py

Asked by an interactive install, update or ramboot when the build was not named
with --tag or --channel.  Only releases that carry the AP's model are offered.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("af", os.path.join(HERE, "arista-field.py"))
af = importlib.util.module_from_spec(spec)
sys.modules["af"] = af
spec.loader.exec_module(af)

FAILED = []


def check(name, ok, detail=""):
    print("%s  %s%s" % ("ok  " if ok else "FAIL", name, ("   (%s)" % (detail,)) if detail and not ok else ""))
    if not ok:
        FAILED.append(name)


def rel(build, pre, day, models):
    return {"tag_name": "v2026.10.17.1-%d-g%07x" % (build, build * 4097), "prerelease": pre,
            "published_at": "2026-11-%02dT12:00:00Z" % day, "models": models}


# newest first, as list_releases() returns them
R249 = rel(249, True, 28, {"w118", "o105"})
R247 = rel(247, True, 28, {"c460"})
R239 = rel(239, True, 27, {"c130", "c200", "c230", "c260", "c360", "o105", "w118", "w318"})
R226 = rel(226, True, 23, {"o105"})
R208 = rel(208, True, 21, {"c130"})
R42 = rel(42, False, 10, {"c230", "c260", "c360", "w318"})
RELS = [R249, R247, R239, R226, R208, R42]


def run(model, answers, rels=RELS, default_rel=None):
    """What choose_build() returns and says, for these typed answers."""
    said, asked, it = [], [], iter(answers)
    saved = (af.list_releases, af.release_carries, af.ask, af.tell)
    af.list_releases = lambda channel="stable": list(rels)
    af.release_carries = lambda r, models: models[0] in r["models"]
    af.ask = lambda prompt, hint: (asked.append(prompt), next(it))[1]
    af.tell = lambda msg="": said.append(msg)
    try:
        got = af.choose_build(model, default_rel)
    finally:
        af.list_releases, af.release_carries, af.ask, af.tell = saved
    return got, "\n".join(said), asked


def tag(r):
    return r["tag_name"]


# the C-230: build 42 is accepted, 239 is the newest
got, text, asked = run("c230", ["stable"])
check("stable: the newest accepted build carrying the model", got and got["tag"] == tag(R42) and not got["testing"], got)
check("the screen shows both stable and latest, with build numbers",
      "stable" in text and "build 42" in text and "latest" in text and "build 239" in text, text)
check("a build that lacks the model is never offered (249, 247)", "249" not in text and "247" not in text, text)
got, _, _ = run("c230", ["latest"])
check("latest: the newest of any, testing included", got and got["tag"] == tag(R239) and got["testing"], got)
got, _, _ = run("c230", ["239"])
check("a build number picks that build", got and got["tag"] == tag(R239), got)
got, _, _ = run("c230", ["build 42"])
check("'build 42' works as well as '42'", got and got["tag"] == tag(R42), got)
got, text, asked = run("c230", ["208", "226", "239"])
check("a number whose build lacks this model is refused, and the question repeats",
      got and got["tag"] == tag(R239) and len(asked) == 3 and "no build 208" in text.lower(), (got, text))
got, text, _ = run("c230", ["999", "42"])
check("a number that does not exist is refused and asked again", got and got["tag"] == tag(R42) and "no build 999" in text.lower(), text)
got, _, _ = run("c230", [""], default_rel={"tag": tag(R42)})
check("Enter keeps the default (the build an unattended run takes)", got is None)
check("the default is named in the prompt", "[stable]" in run("c230", [""], default_rel={"tag": tag(R42)})[2][0])
check("a default that is neither stable nor latest is shown as its number",
      "[226]" in run("o105", [""], default_rel={"tag": tag(R226)})[2][0])
got, _, _ = run("c230", ["q"])
check("q stops without a build", got == "stop")
got, _, _ = run("c230", [tag(R239)])
check("the whole tag works too", got and got["tag"] == tag(R239), got)

# a model with no accepted build: stable has nothing to offer
got, text, asked = run("o105", ["stable", "latest"])
check("stable with no accepted build says so and asks again",
      got and got["tag"] == tag(R249) and "no build has been accepted" in text.lower() and len(asked) == 2, (got, text))
check("the O-105 screen offers its other builds by number", "239" in text and "226" in text, text)

# one build only (the C-460): the same question, every answer names that build
got, text, asked = run("c460", [""])
check("one build carries the model (the C-460): still asked the same question, every answer is that build",
      len(asked) == 1 and got is None and "build 247" in text and "latest" in text, (got, text, asked))
got, _, _ = run("c460", ["latest"])
check("  latest names the same build", got and got["tag"] == tag(R247))
got, _, _ = run("c460", ["247"])
check("  and so does its number", got and got["tag"] == tag(R247))
got, text, asked = run("c460", ["stable", "latest"])
check("  stable on a testing-only model says none yet, then asks again",
      len(asked) == 2 and "no build has been accepted" in text.lower() and got["tag"] == tag(R247), (got, text))
got, text, asked = run("c130", ["208"])
check("two builds carry the C-130 (239 and 208): asked", asked and got and got["tag"] == tag(R208), (got, asked))

# stable == latest after the promote: said once
promoted = [dict(r, prerelease=False) if r is R239 else r for r in RELS]
got, text, _ = run("c360", ["stable"], rels=[promoted[2], R42])
check("when stable is also the latest it says so, one line",
      got and got["tag"] == tag(R239) and "also the latest" in text and text.count("build 239") == 1, text)

# after Sunday's promote (porting session, 11-28): 239 and 249 (W-118, O-105) and 247 (C-460)
# all accepted; 249 is newer than 239, so the W-118 and O-105 get 249 and the rest 239
P239 = dict(R239, prerelease=False)          # still carries all eight models
P249 = dict(R249, prerelease=False)
P247 = dict(R247, prerelease=False)
PROMOTED = [P249, P247, P239, R226, R208, R42]
for model, want, others in (("w118", P249, ""), ("o105", P249, ""), ("c230", P239, ""), ("c130", P239, ""),
                            ("c360", P239, ""), ("w318", P239, "")):
    got, text, _ = run(model, ["stable"], rels=PROMOTED)
    check("after the promote, stable for the %s is build %d" % (model.upper(), af.build_num(tag(want))),
          got and got["tag"] == tag(want) and not got["testing"], (got, text))
got, text, asked = run("c460", [""], rels=PROMOTED)
check("after the promote, the C-460 is still asked; stable is its only build, 247, and also the latest",
      len(asked) == 1 and got is None and "also the latest" in text and "build 247" in text, (got, text))
got, text, _ = run("w118", [""], rels=PROMOTED, default_rel={"tag": tag(P249)})
check("the W-118's default is stable, and stable is also the latest", got is None and "also the latest" in text, text)
got, text, _ = run("c230", [""], rels=PROMOTED, default_rel={"tag": tag(P239)})
check("the C-230's stable and latest are the same build 239 and the screen lists the old build 42",
      "also the latest" in text and "42" in text, text)

print()
print("%d failed" % len(FAILED) if FAILED else "all passed")
sys.exit(1 if FAILED else 0)
