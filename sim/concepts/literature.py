"""Collect paper records from OpenAlex for the topics of the study: python3 literature.py <out.json>"""
import json, sys, time, urllib.parse, urllib.request

TOPICS = {
    "imaging sonar counts fish in rivers": ["DIDSON fish river", "ARIS sonar salmon", "imaging sonar fish counting river", "acoustic camera fish migration"],
    "side scan finds fish": ["side-scan sonar fish abundance", "side-scan sonar sturgeon detection", "recreational side scan sonar fish"],
    "echo strength of fish": ["target strength salmon side aspect", "fish target strength high frequency aspect angle", "target strength cyprinid barbel"],
    "shallow water limits": ["horizontal hydroacoustics shallow river fish", "acoustic multipath very shallow water fish detection", "split-beam sonar salmon river bottom"],
    "fish near the bottom": ["acoustic dead zone near bottom fish echosounder", "demersal fish detection near seabed echo"],
    "echo of stony beds": ["backscatter gravel cobble seabed high frequency", "riverbed acoustic backscatter gravel"],
    "boat scares fish": ["fish avoidance survey vessel shallow", "uncrewed surface vehicle fish acoustic survey", "salmon reaction boat river"],
    "sparse and crossed arrays": ["sparse array 3D sonar imaging", "Mills cross multibeam low cost", "MIMO sonar imaging array", "row-column array ultrasound imaging"],
    "low-cost sonar": ["low-cost echosounder open source", "low-cost multibeam sonar", "low-cost unmanned surface vehicle bathymetry river"],
    "moving fish against static bed": ["sonar background subtraction fish tracking", "deep learning fish detection imaging sonar", "fish tail beat sonar species"],
    "where salmon and barbel rest": ["Atlantic salmon adult holding pool habitat river", "barbel Barbus barbus habitat river telemetry", "asp Leuciscus aspius river migration"],
    "fish finder live sonar": ["forward-facing sonar anglers", "live imaging sonar recreational fishing"],
}


def get(q, page=1):
    u = "https://api.openalex.org/works?" + urllib.parse.urlencode({"search": q, "per-page": 50, "page": page,
        "select": "id,title,publication_year,doi,cited_by_count,abstract_inverted_index,type"})
    for k in range(4):
        try: return json.load(urllib.request.urlopen(u, timeout=40))["results"]
        except Exception as e: err = e; time.sleep(3 * (k + 1))
    print("failed", q, err); return []


if __name__ == "__main__":
    P = {}
    for topic, qs in TOPICS.items():
        for q in qs:
            for w in get(q):
                inv = w.pop("abstract_inverted_index") or {}; pos = sorted((i, t) for t, v in inv.items() for i in v)
                w["abstract"] = " ".join(t for _, t in pos); P.setdefault(w["id"], dict(w, topics=[]))["topics"].append(topic); time.sleep(0)
            time.sleep(.3)
    json.dump(list(P.values()), open(sys.argv[1], "w")); print(len(P), "papers,", sum(bool(p["abstract"]) for p in P.values()), "with abstract")
