"""Adapt the existing regression entry points for one process.
All assertion bodies are preserved; buffering is set only by the new main."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
COMPONENTS={"consumer.m":"ab_r6_component","xpc_test.c":"ab_r7_component","kernel_baseline.c":"ab_r8_component"}
def adapt(source,entry):
    if source.count("int main(void) {")!=1 or source.count("setvbuf(stdout,NULL,_IONBF,0);")!=1:
        raise ValueError("Component entry signature changed")
    return source.replace("int main(void) {",f"int {entry}(void) {{").replace("setvbuf(stdout,NULL,_IONBF,0);","/* Buffering configured by R9 main. */")
def generate(dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    for name,entry in COMPONENTS.items():
        (dest/name).write_text(adapt((ROOT/name).read_text(),entry))
if __name__=="__main__": generate(sys.argv[1])
