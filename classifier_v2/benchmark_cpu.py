"""Measure a real candidate in a clean CPU process using validation photos."""
import sys, pathlib, psutil, time, json, statistics
proc=psutil.Process()
baseline=proc.memory_info().rss
def benchmark(model, manifest):
    import onnxruntime as ort
    from kit import read_ref, rows, LABELS
    from inference import preprocess
    session=ort.InferenceSession(str(model),providers=['CPUExecutionProvider'])
    candidates=rows(manifest)
    chosen=[]
    for c in LABELS:
        group=[r for r in candidates if r['split']=='val' and r['label']==c and r['approved']=='yes']
        if len(group)<10:raise ValueError('Need ten approved validation photos per label')
        chosen.extend(group[:10])
    timings=[]
    for r in chosen:
        blob=read_ref(r['path'])
        start=time.perf_counter()
        session.run(None,{'image':preprocess(blob)})
        timings.append((time.perf_counter()-start)*1000)
    peak=proc.memory_info().peak_wset
    return dict(peak_additional_bytes=max(0,peak-baseline),samples=len(timings),
        decode_and_session_p95_ms=statistics.quantiles(timings,n=100,method='inclusive')[94])
if __name__=='__main__':
    print(json.dumps(benchmark(*sys.argv[1:])))
