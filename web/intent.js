"use strict";
/* Reads what a message on the Code page is for, so that Infi only designs when it is asked to. Plain rules, no model. */
const Intent = (() => {
  const SITE = /\b(web ?sites?|web ?pages?|home ?pages?|landing ?pages?|one[- ]pager|online (?:store|shop|portfolio)|sites?)\b/;
  const MAKE = /\b(build|make|create|design|develop|generate|need|want|give me|start|set up|launch|building|making|creating|designing)\b/;
  const TRADE = /\b(gym|fitness|yoga|caf[eé]|coffee|bakery|restaurant|hotel|clinic|dentist|doctor|hospital|salon|barber|spa|travel|real estate|architect\w*|construction|builder|interior|law firm|lawyer|account\w+|agency|photograph\w+|studio|music|event|wedding|florist|flower|fashion|boutique|clothing|jewell?ery|school|college|tuition|tutor\w*|daycare|software|startup|app|workshop|garage|bike|farm|pet|vet|charity|ngo|portfolio|ice cream|book ?shop|book ?store|shop|store|business|company|brand|firm|team|club|church|temple|freelanc\w+|designer|artist)\b/;
  const OTHER = /\b(name|logo|recipe|slogan|poem|song|story|joke|email|letter|essay|caption|sentence|list|timetable|schedule)s?\b/;
  const NO = /\b(don'?t|do not|didn'?t|not|never|stop|no need to)\b[^.,;]{0,24}\b(build|make|design|create|need|want|building|making|designing|creating|website)\b/;
  const ASKING = /^(how|why|what|when|where|who|whom|whose|which|is|are|am|was|were|does|do|did|should|has|have|explain|tell|teach|define|describe|help)\b/;
  const HELLO = /^(hi+|he+y+|hello+|hell?o|hey+a|yo|hola|namaste|good (?:morning|afternoon|evening|night)|thanks?|thank you|thx|bye|goodbye|see you|ok(?:ay)?|cool|nice|great|wow|lol|haha+|hmm+|sup|what'?s up)\b/;
  const FILLER = new Set(("a an the me my our us i we you your it its is are be to for of in on and or with please pls just can could would will want need like some something one new whole full entire complete simple nice good great cool best " +
    "really very now today here so also ok okay yes hey hi hello infi build make create design develop generate give start set up launch building making creating designing get have let lets go ahead website websites web site sites page pages homepage homepages home landing " +
    "modern clean minimal minimalist elegant dark light bold playful calm cinematic editorial colourful colorful animated animations animation motion beautiful professional premium stylish that this looks look feel feels should s m ll d " +
    "red blue green yellow orange pink purple black white gold teal brown sky cream lime").split(" "));
  const PARTS = /\b(web ?site|site|pages?|headline|heading|title|tagline|colou?rs?|background|buttons?|fonts?|text|words|photos?|pictures?|images?|scene|motion|animations?|animated|dark(?:er)?|light(?:er)?|menu|section|design|layout|people|customers?|visitors?|clients?|pay|payments?|book|bookings?|order|form|map|logo|links?|contact|offers?|steps?|address|phone)\b/;
  const EDIT = /^(make|change|add|remove|use|set|put|turn|rename|replace|give|delete|move|call|swap|try|switch|build|increase|reduce|show|hide|keep|update|edit|include|drop|cut)\b/;
  const tidy = (t) => t.toLowerCase().replace(/[’‘]/g, "'").replace(/\s+/g, " ").trim();
  const bare = (t) => {  // without a greeting or "can you" in front
    let was; do { was = t; t = t.replace(/^(?:hi+|he+y+|hello+|ok(?:ay)?|so|well|please|pls|infi|yes|yeah|no|thanks?|thank you|and|now|just|there|bro|buddy|man)\b[ ,.!-]*/, "").replace(/^(?:can|could|would|will|do) (?:you|u|we)\b(?: please| just| also)? */, ""); } while (t !== was); return t;
  };
  const detail = (t) => t.replace(/'\w+/g, " ").replace(/[^\p{L}\p{N} ]/gu, " ").split(/\s+/).some((w) => w && !FILLER.has(w));
  const smallTalk = (t) => (HELLO.test(t) || !bare(t)) && t.split(" ").length < 7 && !SITE.test(t);
  const sums = (t) => /^[\d\s+*/x×÷().%=?-]+$/.test(t) && /\d/.test(t);

  /** The first message: "site" (design it), "ask" (wants a website, but hasn't said for what), "offer" (describes a business) or "chat". */
  function first(text) {
    if (text.split(/\s+/).length > 50) {  // a long message: go by its sentences
      if (/^(summari[sz]e|translate|explain|rewrite|correct|proofread|read)\b/.test(bare(tidy(text)))) return "chat";
      const all = text.split(/\n+|(?<=[.!?])\s+/).filter((s) => s.trim()).map(first);
      if (all.includes("site") || all.includes("ask") || /(^|\n)(just |only )?(an? |the )(?:[\w-]+ ){0,3}?(?:web ?site|home ?page|landing page|site)\b[^.\n]*,/i.test(text) && TRADE.test(tidy(text))) return "site";
      return all.includes("offer") ? "offer" : "chat";
    }
    const t = tidy(text), b = bare(t);
    if (NO.test(t) || smallTalk(t) || sums(t)) return "chat";
    const asking = ASKING.test(b) && !/^(what about|help me (?:to )?(?:build|make|create|design))\b/.test(b);
    if (SITE.test(b)) {
      if (asking) return MAKE.test(b) && /\b(my|our)\b/.test(b) && TRADE.test(b) ? "offer" : "chat";
      if (MAKE.test(b) || /^(?:an? |the |my |our )?(?:[\w-]+ ){0,4}?(?:web ?site|web ?page|home ?page|landing ?page|site)\b/.test(b) && !/\b(is|has|was|isn't|won't|doesn't)\b/.test(b)) return detail(b) ? "site" : "ask";
    }
    if (asking || OTHER.test(b) || /\?$/.test(b)) return "chat";
    if (/^(build|design|create|make)\b/.test(b) && /\b(for|called|named)\b/.test(b) && TRADE.test(b)) return "site";
    return TRADE.test(b) && (/\b(called|named)\b/.test(b) || /^(?:an?|the|my|our) /.test(b) || /\b(i|we) (?:run|own|have|sell|do|offer)\b/.test(b)) ? "offer" : "chat";
  }
  /** The reply to "what is it for?": true if it answers that. */
  const answers = (text) => { const t = tidy(text), b = bare(t); return !NO.test(t) && !smallTalk(t) && !sums(t) && !ASKING.test(b) && !/\?$/.test(b) && detail(b); };
  /** With a website open: true if the message is about the website, false if it's only talk. */
  function change(text) {
    const t = tidy(text), b = bare(t);
    if (smallTalk(t) || sums(t)) return false;
    if (EDIT.test(b)) return !/\b(joke|poem|song|story|recipe)\b/.test(b);
    if (ASKING.test(b) || /^(write|sing|calculate|translate)\b/.test(b) || /\?$/.test(t)) return PARTS.test(b);
    return !/^(i'?m|i am|my name is|weather)\b/.test(b);
  }
  return { first, answers, change };
})();
if (typeof module !== "undefined") module.exports = Intent;
