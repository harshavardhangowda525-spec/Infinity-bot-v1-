// What a message on the Code page is taken for. Run by test_app.py, or: node tests/intent.js
const Intent = require("../web/intent.js");
const FIRST = {
  chat: ["hello", "hey", "Hey!", "hi there", "hello infi", "hey how are you?", "how are you", "good morning", "thanks", "who are you?", "what can you do", "what is a website?", "how do I make a website?", "who painted the Mona Lisa?", "What is 15% of 2400?", "2+2", "tell me a joke", "weather in Bangalore", "can you tell me a joke", "I'm bored", "what's the best gym in Pune?", "don't design anything", "I didn't ask you to design a website", "give me a name for my cafe", "write a poem", "my name is Asha", "okay", "is it going to rain today", "what time is it in Tokyo", "my website is slow", "I love coffee", "should I start a gym"],
  site: ["Build me a website for my gym", "A gym website called Loha in Bangalore, dark", "can you design a website for a bakery called Crumb Yard?", "I need a landing page for my yoga studio", "hey, make a site for my law firm", "Website for a small travel company called Far North. Trekking and family trips, calm, in sky blue.", "I'm a photographer in Goa and need a website for weddings, portraits and events. Elegant, black with gold.", "Build a dark website for Ember, a night cafe in Kochi. Filter coffee, breakfast and cakes. Use orange.", "A website for my bakery Crumb Yard in Pune. We make sourdough, cookies and birthday cakes. Warm and fun, in yellow.", "design a homepage for Rahul", "make something for my bakery called Oven", "hello can you build me a website for my restaurant", "I want a website for my dental clinic"],
  ask: ["build me a website", "can you make a website?", "I want a modern dark website", "design a homepage please", "do you make websites?", "create a website for me"],
  offer: ["A gym called Loha in Bangalore. Dark and bold", "I run a bakery in Pune", "we have a flower shop called Nila", "how can I build a website for my cafe?"],
};
const CHANGE = {
  true: ["make it blue", "can you make it darker?", "change the headline", "add a page for prices", "can people pay online", "more playful", "blue please", "why is the background so dark?", "my phone number is 98765 43210", "I want it to feel calmer", "build the whole website", "no, use green"],
  false: ["hello", "hey", "how are you?", "who are you", "tell me a joke", "what is 2+2?", "what's the weather in Pune?", "thanks!", "who painted the Mona Lisa", "can you tell me a joke?", "I'm tired", "nice"],
};
let wrong = 0, all = 0;
const see = (want, got, text) => { all++; if (String(want) !== String(got)) { wrong++; console.log(`"${text}" was taken for ${got}, not ${want}`); } };
for (const [want, list] of Object.entries(FIRST)) for (const t of list) see(want, Intent.first(t), t);
for (const [want, list] of Object.entries(CHANGE)) for (const t of list) see(want, Intent.change(t), t);
for (const [want, t] of [[true, "a bakery in Pune called Oven"], [true, "my photography"], [false, "hello"], [false, "what do you mean?"], [false, "why"]]) see(want, Intent.answers(t), t);
console.log(`${all - wrong} of ${all} right`); process.exit(wrong ? 1 : 0);
