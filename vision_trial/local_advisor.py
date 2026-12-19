"""Local CLIP image verification. All returned suggestions require confirmation."""
from functools import lru_cache
import hashlib
from pathlib import Path

import numpy as np
import torch
from PIL import ImageOps
from regional import concepts
from specialist import paired, lens
from vision import keys, scores, supplement
from mvp_advisor import C, transform, letterbox


@lru_cache(maxsize=1)
def scene_head():
    path = Path(__file__).with_name('mvp5') / 'scene-head.npz'
    if hashlib.sha256(path.read_bytes()).hexdigest() != 'b98fee7cb75b72c5cbddd6e5887f386e8f7d1451c93b9531e5a4359cfacf61f8':
        raise ValueError('Scene model checksum mismatch')
    with np.load(path, allow_pickle=False) as data:
        w, b = data['weight'], data['bias']
        if (list(data['classes']) != list(C) or w.shape != (5, 512) or b.shape != (5,)
                or not np.isfinite(w).all() or not np.isfinite(b).all()):
            raise ValueError('Invalid scene model')
    return w, b


def background_score(features):
    w, b = scene_head()
    logits = features[:2] @ w.T + b
    scores = np.exp(logits - logits.max(1, keepdims=True))
    return (scores[:, -1] / scores.sum(1)).mean()


@lru_cache(maxsize=5)
def verification_head(name):
    expected, labels = {
        'street9': ('4693e8a716ae3bd5ecc6281a437b228024b76557c8487e2d6e5d9dda9f009de7', ['electricity', 'water', 'pothole', 'background']),
        'street8': ('3c11e4ae6fa73cb0366061d5f482599685c6261e083dd6b07602a62e8f31254e', ['electricity', 'water', 'pothole', 'background']),
        'street': ('8de9c42b6189cb20e3a3ca5360a361c2ba0db11931e8c1cf1704b585367f0bee', ['electricity', 'water', 'pothole', 'background']),
        'damage': ('b9f6f8655d02d1b3618612024594cfd3f40b8d36359c6f1160030325abfdea86', ['electricity', 'water', 'infrastructure', 'background']),
        'incident': ('54b97ae9e33e427219136f0d6a512a448996107dd8af6fdec48bb459904dc4a5', ['electricity', 'water', 'open_manhole', 'background']),
    }[name]
    path = Path(__file__).with_name('mvp5') / (name + '.npz')
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('Verification model checksum mismatch')
    with np.load(path, allow_pickle=False) as data:
        w, b = data['weight'], data['bias']
        if (list(data['labels']) != labels or w.shape != (4, 512) or b.shape != (4,)
                or not np.isfinite(w).all() or not np.isfinite(b).all()):
            raise ValueError('Invalid verification model')
    return w, b


def damage_scores(features, name='damage'):
    w, b = verification_head(name)
    logits = features @ w.T + b
    scores = np.exp(logits - logits.max(1, keepdims=True))
    return scores / scores.sum(1, keepdims=True)


def recover_uncertain(raw, context, detail, cnn, fixture, flow, references, contrast,
                      housing, dark, floor, margin, scores):
    """Only reconsider abstentions with corroborating scene and region evidence."""
    scene = raw[:2].mean(0)
    target = int(scene[:6].argmax())
    choice = scores.argmax(1)
    support = scores[:2].mean(0)
    pairs = contrast[:, ::2] - contrast[:, 1::2]
    if scene[target] < floor or dark > .5:
        return None
    if target == 2:
        broken = fixture[:, :5].max(1) - fixture[:, 5:10].max(1)
        if (support[0] >= .8 and (choice == 0).sum() >= 6 and scene[2] > scene[6]
                and pairs[:, 1].mean() >= margin and pairs[:, 0].mean() > 0
                and (detail[:2, 0] > detail[:2, 1]).any()
                and (detail[2:, 0] > detail[2:, 1]).any()
                and (context[:, 8] - context[:, 7]).mean() > margin
                and broken.mean() > margin / 2
                and fixture[:2, 18:24].max() <= fixture[:2, :13].max() + margin):
            return 'electricity'
    elif target in (0, 3):
        # A water main failure may look like road damage in the full frame.
        if (scene[3] >= floor and scene[3] >= scene.max() - margin
                and (choice[2:] == 1).sum() >= 3 and support[1] >= .4
                and (context[:, 11] - context[:, 12]).mean() > margin
                and pairs[:, 2].mean() > 0):
            return 'water'
    elif target == 4:
        openings = raw.argmax(1) == 4
        if (openings[:2].any() and openings[2:].any() and scene[4] >= scene[6] - margin
                and (pairs[:2, 3] > 0).all() and pairs[:, 3].mean() > 0
                and (choice == 2).sum() >= 2 and scores[2:, 2].max() > .4
                and (detail[:, 4] - detail[:, 3]).mean() > -margin
                and (context[:, 5] - context[:, 4]).mean() > -margin):
            return 'open_manhole'
    return None


def decide_views(raw, context, detail, cnn, fixture, flow, references, contrast, housing, dark, floor, margin, background=None, damage=None):
    # Two scene views preserve context. The other views cover overlapping details.
    scene = raw[:2].mean(axis=0)
    target = int(scene[:6].argmax())
    gap = raw[:, target] - np.delete(raw, target, axis=1).max(axis=1)
    votes = (raw[:, :6].argmax(1) == target).sum()
    wins = (gap > 0).sum()
    support = int((gap[2:] >= margin).sum())
    consensus = int((gap >= 0).sum())
    strong = gap[:2].mean() >= margin
    visible = scene[target] >= floor
    if not visible:
        return None
    # Contrast groups compare damaged fixtures, pole types, leaks, open
    # shafts and collapsed structures against their corresponding negatives.
    differences = contrast[:, ::2] - contrast[:, 1::2]
    paired_gaps = differences[:2].mean(axis=0)
    c = context[:2].mean(axis=0)
    d = detail[:2].mean(axis=0)
    trained = C[int(cnn.argmax())] if cnn.max() >= .9 else None
    # This small supervised head can corroborate a scene candidate only.
    # Its four outputs are relative scores, not calibrated probabilities.
    def corroborates(index):
        if damage is None:
            return False
        scores = damage[:2].mean(0)
        return (scores.argmax() == index and (scores[index] > .5 or scores[index] - scores[3] >= .1)
                and (damage.argmax(1) == index).sum() >= 3)

    if target in (0, 4):
        if c[2] > max(c[3:6]) or (target == 0 and c[6] >= c[3] + margin):
            return None
        if target == 4:
            if d[2] > max(d[3:]) and c[3] > c[6] and (raw[2:].argmax(1)==0).sum() >= 2:
                return 'pothole'
            if paired_gaps[3] < 0 or (d[3] > d[4] + margin and c[4] > c[5]):
                return None
            if background is not None and background > .60 and scene[4] < scene[6]:
                return None
            if strong or (paired_gaps[3] >= margin and consensus >= 2) or (consensus >= 4 and gap[:2].mean() >= 0 and d[4] >= d[3] - margin) or (
                (gap[2:] > 0).sum() >= 2 and d[4] > d[2] + margin and c[5] >= c[4] - margin):
                return keys[target]
            return None
        # Require road texture and reject water jets, covers and smooth roads.
        if (background is not None and background < .60 and votes >= 6 and wins >= 3
                and (detail[:, 2] - detail[:, 3:].max(1)).mean() >= margin
                and (context[:, 3] - context[:, 6]).mean() >= 0
                and (context[:, 3] > context[:, 2]).sum() >= 5
                and (flow[:, :4].max(1) - flow[:, 4:].max(1)).mean() < -margin):
            return keys[target]
        if strong or (c[3] > c[6] and d[2] > max(d[3:]) + margin and (support >= 2 or consensus >= 4) and gap[:2].mean() > 0):
            return keys[target]
    elif target == 2:
        # A working lamp, pole or overhead cables alone are not evidence of damage.
        # In storm scenes a fallen tree or displaced pavement can look
        # like a fallen pole. Defer when the scene margin is small and
        # two or more local views consistently point to another issue.
        other = np.bincount(raw[2:].argmax(axis=1), minlength=7)[:6]
        other[target] = 0
        if not strong and other.max() >= 2 and references[0].argmax() != 1:
            return None
        broken = fixture[:, :5].max(1) - fixture[:, 5:10].max(1)
        fallen = fixture[:, 24:28].max(1) - fixture[:, 28:].max(1)
        # A pole in the wide shot can obscure a damaged lamp. Require
        # corroborating damage and pole-type evidence across the crops.
        regional_damage = (votes >= 6 and wins >= 5 and dark < .5
                           and (detail[:, 0] - detail[:, 1]).mean() >= margin
                           and (context[:, 8] - context[:, 7]).mean() > 0
                           and differences[:, 1].mean() > -margin)
        if c[7] > c[8] + margin or dark > .5 or (paired_gaps[1] < -margin and not regional_damage):
            return None
        if (housing[:2] >= margin).all() and paired_gaps[0] > 0 and consensus >= 2 and c[8] > c[7]:
            return keys[target]
        if c[1] > c[0] + margin and (d[1] > d[0] + margin/2 or (gap[2:] <= 0).any()):
            return None
        if fixture[:2,18:24].max() > fixture[:2,:13].max() + margin:
            return None
        if consensus >= 5 and paired_gaps[1] >= margin and references[0].argmax() == 1 and c[0] >= floor and d[0] + margin > d[1] and c[0] > c[1] - 2 * margin:
            return keys[target]
        if (corroborates(0) and scene[2] > scene[6] and broken.mean() >= margin
                and differences[:, 0].mean() >= margin and differences[:, 1].mean() > 0
                and (context[:, 8] - context[:, 7]).mean() >= margin):
            return keys[target]
        if regional_damage:
            return keys[target]
        if broken[:2].mean() < 0 and c[0] - c[1] < margin and support < 2:
            return None
        if (broken[:2].mean() > 0 or c[0] > c[1]) and consensus >= 3:
            return keys[target]
        if consensus >= 5 and fallen[:2].mean() >= margin and d[0] >= d[1]:
            return keys[target]
    elif target == 1:
        if strong or (trained == 'garbage' and consensus >= 4) or (support >= 2 and c[9] > c[10]):
            return keys[target]
    elif target == 3:
        outflow = flow[:,:4].max(1) - flow[:,4:].max(1)
        if paired_gaps[2] < 0 and c[11] < c[12]:
            return None
        if (corroborates(1) and outflow.mean() >= margin and differences[:, 2].mean() >= margin
                and (context[:, 11] - context[:, 12]).mean() >= margin):
            return keys[target]
        if (strong or (consensus >= 5 and (gap.max() >= margin or outflow[:2].mean() >= margin))
                or (paired_gaps[2] >= margin and c[11] > c[12] and references[0].argmax() == 0)):
            return keys[target]
    elif target == 5:
        if (votes >= 5 and wins >= 4 and gap.max() >= margin
                and (context[:, 13] - context[:, 14]).mean() > 0):
            return keys[target]
        if (corroborates(2) and wins >= 3 and votes >= 5 and scene[5] >= scene[6]
                and differences[:, 4].mean() > -margin and c[13] > c[14] - margin):
            return keys[target]
        wall = (differences[2:,4] >= margin) & (context[2:,13] > context[2:,14])
        if strong or (gap[:2].mean() > 0 and c[13] - c[14] >= margin) or (wall.sum() >= 2 and paired_gaps[4] > 0 and c[13] > c[14]):
            return keys[target]
    return None


def street_check(decision, features, raw, context, detail, cnn, fixture, flow,
                 references, contrast, housing, dark, floor, margin):
    scene = raw[:2].mean(0)
    target = scene[:6].argmax()
    # A cluttered roadside can resemble a fallen fixture. Require both a
    # trained waste prediction and independent litter context to switch.
    if (decision == 'electricity' and cnn[1] > .95 and scene[1] >= floor
            and (context[:, 9] - context[:, 10]).mean() > margin):
        return 'garbage'
    if decision or dark > .5 or scene[target] < floor:
        return decision
    # Attached wiring and leaning fixtures can resemble utility poles. Require
    # both fixture damage and separation from utility hardware across views.
    broken = fixture[:, :5].max(1) - fixture[:, 5:10].max(1)
    hardware = fixture[:2, :13].max() - fixture[:2, 18:24].max()
    specialist = damage_scores(features, 'street')
    support = specialist[:2].mean(0)
    votes = specialist.argmax(1)
    pairs = contrast[:, ::2] - contrast[:, 1::2]
    if target in (0, 2, 3):
        updated = damage_scores(features, 'street9')
        regional = updated.argmax(1)
        if (target == 2 and hardware > margin and broken.mean() > margin / 2
                and (detail[:, 0] - detail[:, 1]).mean() > margin / 2
                and pairs[:, 0].mean() > margin / 2 and updated[:2, 0].mean() > .4
                and ((regional[:2] == 0).all()
                     or (regional[1] == 0 and support[0] > .6 and (votes == 0).sum() >= 4))):
            return 'electricity'
        # Ruptured pipes may look like cavities. Demand regional agreement
        # and a strong leak-versus-standing-water contrast to override that cue.
        if (target in (0, 3) and scene[3] >= floor and updated[:2, 1].mean() > .8
                and (regional == 1).sum() >= 6 and pairs[:, 2].mean() > margin):
            return 'water'
    # A strong lamp identity alone is insufficient when housing appears intact.
    if (target == 2 and housing[:2].mean() < 0 and broken.mean() < margin / 2
            and hardware < margin and pairs[:, 0].mean() < margin):
        return None
    if (target == 0 and support[2] > .8 and (votes == 2).sum() >= 5
            and scene[0] > scene[6] and (raw.argmax(1) == 0).sum() >= 4
            and (detail[:, 2] - detail[:, 3:].max(1)).mean() > 0
            and (context[:, 11] - context[:, 12]).mean() < 0):
        return 'pothole'
    if (target == 2 and support[0] > .75 and (votes == 0).sum() >= 5
            and scene[2] >= scene[6] - margin and pairs[:, 1].mean() > 0
            and (context[:, 8] - context[:, 7]).mean() > margin
            and (detail[:2, 0] > detail[:2, 1]).any()
            and fixture[:2, 18:24].max() <= fixture[:2, :13].max() + margin):
        return 'electricity'
    if (target in (0, 2, 3) and support[1] > .5 and (votes == 1).sum() >= 4
            and scene[3] >= floor and scene[3] >= scene[target] - margin * 2
            and pairs[:, 2].mean() > 0 and (context[:, 11] - context[:, 12]).mean() > margin / 2):
        return 'water'
    # For diffuse flooding, require agreement across both learned checks,
    # visible flow in a scene view and leak context across local regions.
    if (target in (0, 2, 3) and scene[3] >= floor and scene[3] >= scene.max() - margin * 2
            and (votes == 1).sum() >= 4 and (context[:, 11] - context[:, 12]).mean() > margin / 2
            and (flow[:2, :4].max(1) > flow[:2, 4:].max(1)).any()
            and (damage_scores(features, 'incident').argmax(1) == 1).sum() >= 4):
        return 'water'
    # Recheck abstentions only. The two training sets overlap, so require
    # additional visual context rather than multiplying model probabilities.
    if target in (0, 2, 3):
        extended = damage_scores(features, 'street8')
        consensus = np.minimum(support, extended[:2].mean(0))
        agreement = votes == extended.argmax(1)
        if (target == 2 and scene[2] >= scene[6] - margin / 4 and consensus[0] > .6
                and (agreement & (votes == 0)).sum() >= 4
                and pairs[:, 1].mean() > 0 and (detail[:, 0] - detail[:, 1]).mean() > 0):
            return 'electricity'
        if (scene[3] >= floor and consensus[1] > .8
                and (agreement & (votes == 1)).sum() >= 5
                and pairs[:, 2].mean() > 0 and (context[:, 11] - context[:, 12]).mean() > 0):
            return 'water'
    return None


@torch.inference_mode()
def suggest(image, model, cfg):
    w,h = image.size
    padded = ImageOps.pad(image,(336,336),color=image.resize((1,1)).getpixel((0,0)))
    crops = [image.crop((round(w*x),round(h*y),round(w*(x+.65)),round(h*(y+.65))))
             for x,y in [(0,0),(.35,0),(0,.35),(.35,.35),(.175,.175)]]
    features = model.encode([image,padded,*crops])
    params = cfg['clip']
    raw = supplement(scores(features,model.text,params['expanded'],params['alpha']),features,cfg['vectors'])
    ctx,detail = concepts(features,cfg,'clip')
    advisor = cfg['advisor']
    state = advisor.s
    vector = advisor.model(transform(letterbox(image))[None])
    prob = (advisor.head((vector-state['mean'])/state['sd'])/state['temp']).softmax(1)[0].numpy()
    bank = np.stack([advisor.bank['clip'+k] for k in ['water','electricity','background']])
    inputs = (raw-np.asarray(params['offset']),ctx,detail,prob,features@cfg['fixture'].T,
              features@cfg['flow_clip'].T,features@bank.T,
              paired(features,cfg['contrast']),np.subtract(*lens(features,cfg['housing_clip'])))
    if not all(np.isfinite(item).all() for item in inputs):
        raise ValueError('Invalid image features')
    dark = np.mean(np.asarray(image.convert('L').resize((128,128)))<16)
    args = (*inputs, dark, params['floor'], params['margin'])
    decision = decide_views(*args, background_score(features), damage_scores(features))
    decision = decision or recover_uncertain(*args, damage_scores(features, 'incident'))
    return street_check(decision, features, *args)
