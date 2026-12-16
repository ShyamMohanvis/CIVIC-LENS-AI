from worker import *
import open_clip
torch.set_num_threads(4)
phrases=[
'broken street lamp with its head hanging by the electrical cable','a detached streetlight fixture dangling down from the end of a metal arm','a damaged street light with a loose lamp head hanging vertically','a streetlight missing its lamp with exposed wires','a smashed street lamp with the cover falling off',
'intact street lights mounted firmly on their arms','a normal upright streetlamp against the sky','undamaged decorative pendant lantern suspended from a pole','a working illuminated street lamp','a pair of normal street lights in daylight',
'a streetlight lamp head on a tall pole','a public road lighting fixture against the sky','a lamp post beside the road',
'overhead power lines and electricity pylons','hanging traffic signals and road signs','a security camera on a pole','a hanging indoor pendant lamp','a crane or a utility pole']
phrases += ['a broken traffic light knocked over on the pavement','a traffic signal hanging from a wire over the intersection','a pedestrian crossing signal on the ground','a traffic signal seen from the side','a pole with a loose string attached to it','a CCTV surveillance camera with cables',
 'a street lamp pole knocked down by a fallen tree','a damaged streetlight tangled in tree branches after a storm','a fallen street lighting pole with a concrete base','a snapped lamp post on the pavement',
 'a fallen tree in a forest','a tree blocking a path','a fallen utility pole and overhead cables','a fallen street sign']
if __name__=='__main__':
 assert digest(v3/'clip.pt')==weights['clip']
 m=open_clip.load_openai_model(str(v3/'clip.pt'),device='cpu',precision='fp32').eval()
 with torch.inference_mode():
  tokens=open_clip.get_tokenizer('ViT-B-32')(['a photograph of '+p for p in phrases])
  np.save('context.npy',torch.nn.functional.normalize(m.encode_text(tokens).float()).numpy())
