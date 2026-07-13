# Avatar asset generation notes

Generation used the built-in GPT Image workflow with the user's uploaded picture as the identity and visual-style reference. The source was treated as a reference—not overwritten. Every generated atlas uses the same 18-year-old adult identity anchors: long pastel-pink hair, cyan-blue eyes, soft face, blush, and the heart-and-blue-ribbon hair accessory. The redesigned default wardrobe is explicitly adult smart-casual.

The generated sheets used a flat green chroma background. The installed image workflow removed that background locally with a soft matte, despill, and a one-pixel edge contraction; the sheets were then split into individual transparent PNG frames.

## Final project assets — 38 transparent frames

- `public/assets/avatar/viseme-*.png` — twelve locked-camera mouth/blink frames, including EE, AA, OH, OO, FV, and MBP shapes
- `public/assets/avatar/eye-*.png` — six eye-only micro-expression frames: forward, blink, left, right, delighted, and attentive
- `public/assets/avatar/hand-*.png` — six restrained conversational hand gestures
- `public/assets/avatar/react-*.png` — six deliberate listening, thinking, nodding, reassurance, and celebration reactions
- `public/assets/avatar/gesture-*.png` — the original listening, reassurance, thinking, and presenting poses
- `public/assets/avatar/cozy-*.png` — closed/open mouth rose-cardigan outfit
- `public/assets/avatar/evening-*.png` — closed/open mouth tailored navy outfit
- `public/assets/character-reference.webp` — a project copy of the user-supplied reference image

## Prompt specifications

### Viseme atlas

```text
Use case: identity-preserve
Asset type: production sprite atlas for a realtime voice companion web app
Input: the uploaded character as identity and style anchor
Primary request: a precise 3x2 atlas of the same 18-year-old adult anime woman, preserving pink hair, cyan-blue eyes, soft facial proportions, blush, and heart-and-blue-ribbon accessory; replace school-uniform-coded clothing with an ivory high-neck top, cropped lilac jacket, navy high-waisted trousers, and subtle cyan trim
Frames: closed/rest; small M/E; medium A; rounded O; smiling E; blink/closed mouth
Composition: identical locked camera and straight-on three-quarter-body framing, face and shoulders aligned, hands visible
Backdrop: perfectly flat #00ff00 chroma key
Constraints: identity, proportions, outfit, lighting, linework, and palette remain identical; no text, watermark, shadow, props, extra limbs, or green within the subject
```

### Gesture atlas

```text
Use case: identity-preserve
Asset type: production gesture sprite atlas
Inputs: original character anchor plus approved adult animation atlas
Primary request: exact 2x2 atlas with attentive listening, affectionate hand-over-heart reassurance, focused thinking, and capable open-palm presenting gestures
Composition: consistent centered three-quarter-body framing, camera, lighting, eye line, shoulder anchors, and fully visible anatomical hands
Backdrop: perfectly flat #00ff00 chroma key
Constraints: preserve the approved adult identity and lunar-tech outfit; no redesign, age regression, text, watermark, props, shadow, or extra limbs
```

### Wardrobe atlas

```text
Use case: identity-preserve
Asset type: production wardrobe sprite atlas
Inputs: original identity anchor plus approved adult gesture atlas
Primary request: exact 2x2 atlas; left column dusty-rose knit cardigan, ivory camisole, charcoal trousers; right column tailored midnight-navy blazer and pale-lavender blouse; top row closed-mouth idle, bottom row medium-open speaking
Composition: identical straight-on three-quarter-body framing with locked camera, scale, lighting, eye line, and shoulder anchors
Backdrop: perfectly flat #00ff00 chroma key
Constraints: only outfit and mouth state change; adult character; no school uniform, text, watermark, shadow, props, or extra limbs
```

### Eye micro-expression atlas

```text
Use case: identity-preserve
Asset type: production eye and facial micro-movement sprite atlas
Inputs: original identity reference plus the approved lunar-tech production sprite
Primary request: exact 3x2 atlas with neutral forward gaze, natural blink, subtle left gaze, subtle right gaze, delighted eye-smile, and warm attentive brows
Composition: body, hands, head, clothing, hair silhouette, scale, camera, and bottom alignment remain fixed
Backdrop: perfectly flat #00ff00 chroma key
Constraints: change only eyes, eyelids, eyebrows, and tiny facial-expression details; 18-year-old adult; no body sway, outfit drift, text, watermark, or shadow
```

### Conversational hand atlas

```text
Use case: identity-preserve
Asset type: production conversational hand-gesture sprite atlas
Inputs: original identity reference plus the approved lunar-tech production sprite
Primary request: exact 3x2 atlas with a subtle wave, open-palm explanation, one-idea finger, loosely clasped hands, hand over heart, and restrained excited fists
Composition: torso, shoulders, hips, head, camera, and bottom alignment remain almost perfectly fixed
Backdrop: perfectly flat #00ff00 chroma key
Constraints: change only forearms, hands, and necessary sleeve folds; clean anatomy; 18-year-old adult; no dancing, dramatic leaning, text, watermark, or shadow
```

### Attentive reaction atlas

```text
Use case: identity-preserve
Asset type: production occasional reaction-pose sprite atlas
Inputs: original identity reference plus the approved lunar-tech production sprite
Primary request: exact 3x2 atlas with attentive listening, curious tilt, chin-touch thinking, acknowledgement nod, low open-palms reassurance, and a small celebration
Composition: consistent scale, camera, bottom alignment, lighting, identity, and wardrobe
Backdrop: perfectly flat #00ff00 chroma key
Constraints: use these as deliberate reactions rather than continuous speaking frames; clean hands; adult proportions; no dancing, outfit drift, text, watermark, or shadow
```

### Expanded speech-viseme atlas

```text
Use case: identity-preserve
Asset type: production speech-viseme expansion atlas
Inputs: original identity reference plus the approved lunar-tech production sprite
Primary request: exact 3x2 atlas with EE, AA, OH, OO, FV, and MBP mouth shapes
Composition: eyes, hair, head, torso, shoulders, arms, hands, clothing, camera, and bottom alignment remain visually stationary
Backdrop: perfectly flat #00ff00 chroma key
Constraints: change only lips, mouth opening, and minimal jaw line; 18-year-old adult; no body, eye, hand, or outfit movement; no text, watermark, or shadow
```
