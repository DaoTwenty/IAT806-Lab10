# Lab 10 — Designing for Change

In class we took a creature sketch that worked and asked: what happens when it has to change? We cleaned it up with two ideas, and we started to add the third one (personalities):

| Idea                                                                                                | In the sketch                                               |
| --------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **States**: one `state` instead of a pile of true/false variables                                   | the `STATES` list, the `switch` in `update()`, and `show()` |
| **A target**: the creature is _told_ what to react to, so it doesn't care what it is                | `draw()` makes the `target` and hands it to every creature  |
| **Personalities**: everything that makes brave and timid creatures different lives in its own class | `personalities.js`                                          |

In this lab you **add two new behaviours** to the creatures. Each one uses one of the three ideas. They can be very simple.

## Start from the in-class sketch

Use the [`starter/`](starter/) folder. It's the sketch from class, cleaned up a little, with the personalities added:

```
starter/
├── sketch.js           the sketch from class: states, target, Creature
└── personalities.js    new: Personality, Brave, Timid
```

1. In your website repo, copy your `lab-05/` folder and rename the copy `lab-10`.
2. On this repo's GitHub page, click the green **Code** button, then **Download ZIP**. Unzip it.
3. Copy both files from `starter/` into `lab-10/`. Let `sketch.js` replace the old one.
4. In `lab-10/index.html`, add a `<script>` tag for `personalities.js`. It has to come **before** the one for `sketch.js`:

   ```html
   <script src="personalities.js"></script>
   <script src="sketch.js"></script>
   ```

5. Open `lab-10/index.html` with Live Server.

**Check:** 20 yellow and blue creatures jitter around. Move the mouse close and they chase it. Click near them and they turn red and run.

## New: personalities

In class, every creature had a `type`, and `update()` and `show()` asked `if (this.type === "brave") ... else if (this.type === "timid") ...` again and again. To add a third type, you had to find every one of those `if`s.

In the starter, those `if`s are gone. Each creature **has a personality**: an object that knows how to `chase()`, how to `flee()`, and what `color` it is. The creature doesn't check which one it has. It just asks:

```js
case STATES.chasing:
  this.personality.chase(this, target); // "you're a personality, how do I chase?"
```

Open `personalities.js`. There are three classes:

- **`Personality`**: what every personality has. A `color`, a `fleeSpeed`, a `chase()`, and a `flee()` that runs straight away from the target.
- **`Brave`** and **`Timid`** `extends Personality`. Each one passes its colour and flee speed to `super()`, and writes its own `chase()`. They get `flee()` for free from `Personality`.

At the bottom, `randomPersonality()` picks one. `setup()` uses it to give every creature a personality.

So a new kind of creature is one new class in `personalities.js`, plus one word in the list. `sketch.js` doesn't change.

## What to add

Add **two new behaviours**. Pick from the three ideas below. Two different ideas is more interesting, but the same one twice is fine.

### 1. Add a state

Add a name to `STATES`, a new `case` in `update()`, a way **in** and a way **out**, and a new look in `show()`.

Some ideas:

- **Sleeping**: wandering creatures sometimes fall asleep. They wake up when the target comes very close.
- **Dizzy**: after fleeing, they stumble around for a bit before they wander again.
- **Hiding**: when they're scared, they run to a corner and stay there for a while.
- **Dancing**: chasing creatures sometimes stop and spin in a little circle.
- **Playing dead**: click a creature that's already fleeing and it freezes.

### 2. React to something else

The `Creature` class doesn't change. You change **what `draw()` gives it** as the `target`. A target is anything with an `x` and a `y`.

Some ideas:

- **The red ball**: the starter already has it. Make it more interesting: make it move in a circle, or bounce.
- **Food**: press a key to drop food. Creatures go for whichever is closer, the food or the mouse.
- **Your hand**, like in class, with ml5.js handPose.
- **The middle of the canvas** while a key is held down.
- **Thunder**: press a key and every creature gets scared at once.

### 3. Make a new personality

Only touch `personalities.js`. Write a class that `extends Personality`, give it a `chase()`, and add it to the list in `randomPersonality()`. If you want it to flee differently, write its own `flee()` too. It replaces the one from `Personality`.

Some ideas:

- **Shy**: chases, but never gets closer than 70 pixels.
- **Zigzag**: chases in a zigzag.
- **Orbiter**: circles around the target instead of touching it.
- **Teleporter**: doesn't run when it's scared. It jumps to a random spot.
- **Fool**: runs _toward_ the danger when it's scared.

<details>
<summary><b>Hint 1:</b> a dizzy state</summary>

Add it to the list:

```js
const STATES = {
  wandering: "wandering",
  chasing: "chasing",
  fleeing: "fleeing",
  dizzy: "dizzy",
};
```

In `update()`, the fleeing case ends in `dizzy` instead of `wandering`. Then add the new case:

```js
case STATES.fleeing:
  this.personality.flee(this, target);
  if (d > 200) {
    this.state = STATES.dizzy; // was STATES.wandering
  }
  break;

case STATES.dizzy:
  this.x += random(-4, 4);
  this.y += random(-4, 4);
  if (random() < 0.02) {
    this.state = STATES.wandering; // a small chance each frame to get better
  }
  break;
```

Then give it a look in `show()`. Add one more `else if` right after the fleeing one:

```js
} else if (this.state === STATES.dizzy) {
  fill(255, 160, 220);
}
```

</details>

<details>
<summary><b>Hint 2:</b> food</summary>

All of this goes in `sketch.js`, outside the `Creature` class. At the top:

```js
let food = null; // no food yet
```

A new function at the bottom:

```js
function keyPressed() {
  if (key === "f") {
    food = { x: mouseX, y: mouseY };
  }
}
```

In `draw()`, each creature gets its own target: the food if it's closer, the mouse if not.

```js
let mouse = { x: mouseX, y: mouseY };

for (let c of creatures) {
  let target = mouse;
  if (
    food !== null &&
    dist(c.x, c.y, food.x, food.y) < dist(c.x, c.y, mouse.x, mouse.y)
  ) {
    target = food;
  }
  c.update(target);
  c.show(target);
}
```

Draw the food too, so you can see it. You didn't open the `Creature` class at all.

</details>

<details>
<summary><b>Hint 3:</b> your hand</summary>

Add the ml5.js `<script>` tag to `index.html`, before `sketch.js`:

```html
<script src="https://unpkg.com/ml5@1/dist/ml5.js"></script>
```

At the top of `sketch.js`:

```js
let video;
let handPose;
let hands = [];
```

Make `setup()` `async`, and add this at the end of it:

```js
video = createCapture(VIDEO);
video.size(width, height); // the same size as the canvas, so the points line up
video.hide();
handPose = await ml5.handPose();
handPose.detectStart(video, gotHands);
```

The callback, at the bottom:

```js
function gotHands(results) {
  hands = results;
}
```

In `draw()`, use the tip of your index finger when a hand is there:

```js
let target = { x: mouseX, y: mouseY };
if (hands.length > 0) {
  target = hands[0].index_finger_tip;
}
```

The finger tip already has an `x` and a `y`, so it works as a target.

</details>

<details>
<summary><b>Hint 4:</b> a shy personality</summary>

In `personalities.js`, next to `Timid`:

```js
class Shy extends Personality {
  constructor() {
    super([255, 150, 200], 4); // pink, flees fairly fast
  }

  // comes closer, but stops 70 pixels away
  chase(creature, target) {
    if (dist(creature.x, creature.y, target.x, target.y) > 70) {
      creature.x = lerp(creature.x, target.x, 0.03);
      creature.y = lerp(creature.y, target.y, 0.03);
    }
  }
}
```

Then add it to the list at the bottom:

```js
return random([new Brave(), new Timid(), new Shy()]);
```

`creature` is the creature that's asking. Change its `x` and `y` to move it.

</details>

### Bonus

- Use all three ideas.
- Make a state that only one personality goes into.
- Give each personality its own size, not only its own colour. Where do you have to change the code?
- Press a key to give every creature a new personality while the sketch is running: `c.personality = randomPersonality();`

Weird is good. Have fun with it.

Put a **comment** above each change that says which idea it uses and what it does, in your own words.

## How to hand it in

1. Edit `lab-10/index.html`: change the title and the `<h1>` to Lab 10. Write a sentence or two about each behaviour: what it does, and which idea it uses.
2. Change the text that `draw()` writes on the canvas, so people know about any new keys.
3. Add a link to it on `projects/iat-806/index.html`.
4. Commit and sync, then check that it works at:

```
https://your-username.github.io/projects/iat-806/lab-10/
```

In **Canvas**, submit:

1. The link to your live sketch.
2. The link to your `lab-10` folder in your GitHub repo.

Need a reminder on adding a folder to your site? See [section 4 of the personal-website README](https://github.com/IAT-806/personal-website#4-add-a-submission).

## If something doesn't work

Open the browser console (right-click the page → **Inspect** → **Console**) and read the red text.

- **A creature never changes again**: it went into a state with no way out. Every new state needs a line that sets `this.state` to something else.
- **The new state never happens**: nothing sets `this.state` to it. Add `console.log(this.state)` and look.
- **`Personality is not defined`** or **`randomPersonality is not defined`**: the `<script>` tag for `personalities.js` is missing, or it comes after `sketch.js`.
- **`Shy is not defined`**: the class name and the name in the `randomPersonality()` list don't match. `Shy` is not `shy`.
- **The new personality never moves when it chases**: it has no `chase()` of its own, or `chase` is spelled differently.
- **The creatures vanish**: probably `NaN`. Your target has no `x` or `y`. Add `console.log(target)` and look.
- **`ml5 is not defined`**: the ml5.js `<script>` tag is missing, or it comes after `sketch.js`.
- **`await is only valid in async functions`**: `setup()` isn't `async`.
- **Works with Live Server but not on GitHub Pages**: check capital letters in file names.
