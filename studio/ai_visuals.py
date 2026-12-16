"""Generate original illustrative frames locally; no paid inference API."""
import argparse, hashlib, json, time
from pathlib import Path

MODEL="stable-diffusion-v1-5/stable-diffusion-v1-5"
def acquire(storyboard,root,manifest,smoke=False):
    import torch
    from diffusers import StableDiffusionPipeline
    from PIL import Image
    torch.set_num_threads(min(4,torch.get_num_threads()))
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    scenes=json.loads(Path(storyboard).read_text(encoding="utf-8"))
    pipe=StableDiffusionPipeline.from_pretrained(MODEL,torch_dtype=torch.float32)
    pipe=pipe.to("cpu")
    pipe.enable_attention_slicing()
    records=[]
    for i,scene in enumerate(scenes[:1] if smoke else scenes):
        prompt="Cinematic educational engineering documentary illustration, "+scene.get("visual_search",scene["visual"])+", realistic materials, clear composition, no text, no watermark"
        seed=42000+i
        started=time.monotonic()
        result=pipe(prompt,negative_prompt="text, letters, watermark, distorted geometry, blurry",width=640,height=384,num_inference_steps=18,guidance_scale=7.0,generator=torch.Generator(device="cpu").manual_seed(seed))
        if result.nsfw_content_detected and any(result.nsfw_content_detected):
            raise RuntimeError("Image safety check failed")
        name=f"ai-scene-{i:03d}.jpg"
        result.images[0].resize((1280,768),Image.Resampling.LANCZOS).save(root/name,quality=94)
        records.append({"scene":i,"file":name,"sha256":hashlib.sha256((root/name).read_bytes()).hexdigest(),"origin":"original","production_record":{"model":MODEL,"model_license":"CreativeML Open RAIL-M","prompt":prompt,"seed":seed,"native_resolution":"640x384","output_resolution":"1280x768","illustration":True}})
        Path(manifest).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
        print(f"Scene {i} generated in {time.monotonic()-started:.1f}s",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("storyboard","root","manifest"): p.add_argument(arg)
    p.add_argument("--smoke",action="store_true")
    a=p.parse_args();acquire(a.storyboard,a.root,a.manifest,a.smoke)
