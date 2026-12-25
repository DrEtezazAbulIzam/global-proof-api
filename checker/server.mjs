var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __commonJS = (cb, mod) => function __require() {
  try {
    return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
  } catch (e) {
    throw mod = 0, e;
  }
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

// ../../node_modules/is-buffer/index.js
var require_is_buffer = __commonJS({
  "../../node_modules/is-buffer/index.js"(exports, module) {
    module.exports = function isBuffer(obj) {
      return obj != null && obj.constructor != null && typeof obj.constructor.isBuffer === "function" && obj.constructor.isBuffer(obj);
    };
  }
});

// ../../node_modules/nspell/lib/util/rule-codes.js
var require_rule_codes = __commonJS({
  "../../node_modules/nspell/lib/util/rule-codes.js"(exports, module) {
    "use strict";
    module.exports = ruleCodes;
    var NO_CODES = [];
    function ruleCodes(flags, value) {
      var index = 0;
      var result;
      if (!value) return NO_CODES;
      if (flags.FLAG === "long") {
        result = new Array(Math.ceil(value.length / 2));
        while (index < value.length) {
          result[index / 2] = value.slice(index, index + 2);
          index += 2;
        }
        return result;
      }
      return value.split(flags.FLAG === "num" ? "," : "");
    }
  }
});

// ../../node_modules/nspell/lib/util/affix.js
var require_affix = __commonJS({
  "../../node_modules/nspell/lib/util/affix.js"(exports, module) {
    "use strict";
    var parse = require_rule_codes();
    module.exports = affix;
    var push = [].push;
    var alphabet = "etaoinshrdlcumwfgypbvkjxqz".split("");
    var whiteSpaceExpression = /\s+/;
    var defaultKeyboardLayout = [
      "qwertzuop",
      "yxcvbnm",
      "qaw",
      "say",
      "wse",
      "dsx",
      "sy",
      "edr",
      "fdc",
      "dx",
      "rft",
      "gfv",
      "fc",
      "tgz",
      "hgb",
      "gv",
      "zhu",
      "jhn",
      "hb",
      "uji",
      "kjm",
      "jn",
      "iko",
      "lkm"
    ];
    function affix(doc) {
      var rules = /* @__PURE__ */ Object.create(null);
      var compoundRuleCodes = /* @__PURE__ */ Object.create(null);
      var flags = /* @__PURE__ */ Object.create(null);
      var replacementTable = [];
      var conversion = { in: [], out: [] };
      var compoundRules = [];
      var aff = doc.toString("utf8");
      var lines = [];
      var last = 0;
      var index = aff.indexOf("\n");
      var parts;
      var line;
      var ruleType;
      var count;
      var remove;
      var add;
      var source;
      var entry;
      var position;
      var rule;
      var value;
      var offset;
      var character;
      flags.KEY = [];
      while (index > -1) {
        pushLine(aff.slice(last, index));
        last = index + 1;
        index = aff.indexOf("\n", last);
      }
      pushLine(aff.slice(last));
      index = -1;
      while (++index < lines.length) {
        line = lines[index];
        parts = line.split(whiteSpaceExpression);
        ruleType = parts[0];
        if (ruleType === "REP") {
          count = index + parseInt(parts[1], 10);
          while (++index <= count) {
            parts = lines[index].split(whiteSpaceExpression);
            replacementTable.push([parts[1], parts[2]]);
          }
          index--;
        } else if (ruleType === "ICONV" || ruleType === "OCONV") {
          count = index + parseInt(parts[1], 10);
          entry = conversion[ruleType === "ICONV" ? "in" : "out"];
          while (++index <= count) {
            parts = lines[index].split(whiteSpaceExpression);
            entry.push([new RegExp(parts[1], "g"), parts[2]]);
          }
          index--;
        } else if (ruleType === "COMPOUNDRULE") {
          count = index + parseInt(parts[1], 10);
          while (++index <= count) {
            rule = lines[index].split(whiteSpaceExpression)[1];
            position = -1;
            compoundRules.push(rule);
            while (++position < rule.length) {
              compoundRuleCodes[rule.charAt(position)] = [];
            }
          }
          index--;
        } else if (ruleType === "PFX" || ruleType === "SFX") {
          count = index + parseInt(parts[3], 10);
          rule = {
            type: ruleType,
            combineable: parts[2] === "Y",
            entries: []
          };
          rules[parts[1]] = rule;
          while (++index <= count) {
            parts = lines[index].split(whiteSpaceExpression);
            remove = parts[2];
            add = parts[3].split("/");
            source = parts[4];
            entry = {
              add: "",
              remove: "",
              match: "",
              continuation: parse(flags, add[1])
            };
            if (add && add[0] !== "0") {
              entry.add = add[0];
            }
            try {
              if (remove !== "0") {
                entry.remove = ruleType === "SFX" ? end(remove) : remove;
              }
              if (source && source !== ".") {
                entry.match = ruleType === "SFX" ? end(source) : start(source);
              }
            } catch (_) {
              entry = null;
            }
            if (entry) {
              rule.entries.push(entry);
            }
          }
          index--;
        } else if (ruleType === "TRY") {
          source = parts[1];
          offset = -1;
          value = [];
          while (++offset < source.length) {
            character = source.charAt(offset);
            if (character.toLowerCase() === character) {
              value.push(character);
            }
          }
          offset = -1;
          while (++offset < alphabet.length) {
            if (source.indexOf(alphabet[offset]) < 0) {
              value.push(alphabet[offset]);
            }
          }
          flags[ruleType] = value;
        } else if (ruleType === "KEY") {
          push.apply(flags[ruleType], parts[1].split("|"));
        } else if (ruleType === "COMPOUNDMIN") {
          flags[ruleType] = Number(parts[1]);
        } else if (ruleType === "ONLYINCOMPOUND") {
          flags[ruleType] = parts[1];
          compoundRuleCodes[parts[1]] = [];
        } else if (ruleType === "FLAG" || ruleType === "KEEPCASE" || ruleType === "NOSUGGEST" || ruleType === "WORDCHARS") {
          flags[ruleType] = parts[1];
        } else {
          flags[ruleType] = parts[1];
        }
      }
      if (isNaN(flags.COMPOUNDMIN)) {
        flags.COMPOUNDMIN = 3;
      }
      if (!flags.KEY.length) {
        flags.KEY = defaultKeyboardLayout;
      }
      if (!flags.TRY) {
        flags.TRY = alphabet.concat();
      }
      if (!flags.KEEPCASE) {
        flags.KEEPCASE = false;
      }
      return {
        compoundRuleCodes,
        replacementTable,
        conversion,
        compoundRules,
        rules,
        flags
      };
      function pushLine(line2) {
        line2 = line2.trim();
        if (line2 && line2.charCodeAt(0) !== 35) {
          lines.push(line2);
        }
      }
    }
    function end(source) {
      return new RegExp(source + "$");
    }
    function start(source) {
      return new RegExp("^" + source);
    }
  }
});

// ../../node_modules/nspell/lib/util/normalize.js
var require_normalize = __commonJS({
  "../../node_modules/nspell/lib/util/normalize.js"(exports, module) {
    "use strict";
    module.exports = normalize;
    function normalize(value, patterns) {
      var index = -1;
      while (++index < patterns.length) {
        value = value.replace(patterns[index][0], patterns[index][1]);
      }
      return value;
    }
  }
});

// ../../node_modules/nspell/lib/util/flag.js
var require_flag = __commonJS({
  "../../node_modules/nspell/lib/util/flag.js"(exports, module) {
    "use strict";
    module.exports = flag;
    function flag(values, value, flags) {
      return flags && value in values && flags.indexOf(values[value]) > -1;
    }
  }
});

// ../../node_modules/nspell/lib/util/exact.js
var require_exact = __commonJS({
  "../../node_modules/nspell/lib/util/exact.js"(exports, module) {
    "use strict";
    var flag = require_flag();
    module.exports = exact;
    function exact(context, value) {
      var index = -1;
      if (context.data[value]) {
        return !flag(context.flags, "ONLYINCOMPOUND", context.data[value]);
      }
      if (value.length >= context.flags.COMPOUNDMIN) {
        while (++index < context.compoundRules.length) {
          if (context.compoundRules[index].test(value)) {
            return true;
          }
        }
      }
      return false;
    }
  }
});

// ../../node_modules/nspell/lib/util/form.js
var require_form = __commonJS({
  "../../node_modules/nspell/lib/util/form.js"(exports, module) {
    "use strict";
    var normalize = require_normalize();
    var exact = require_exact();
    var flag = require_flag();
    module.exports = form;
    function form(context, value, all) {
      var normal = value.trim();
      var alternative;
      if (!normal) {
        return null;
      }
      normal = normalize(normal, context.conversion.in);
      if (exact(context, normal)) {
        if (!all && flag(context.flags, "FORBIDDENWORD", context.data[normal])) {
          return null;
        }
        return normal;
      }
      if (normal.toUpperCase() === normal) {
        alternative = normal.charAt(0) + normal.slice(1).toLowerCase();
        if (ignore(context.flags, context.data[alternative], all)) {
          return null;
        }
        if (exact(context, alternative)) {
          return alternative;
        }
      }
      alternative = normal.toLowerCase();
      if (alternative !== normal) {
        if (ignore(context.flags, context.data[alternative], all)) {
          return null;
        }
        if (exact(context, alternative)) {
          return alternative;
        }
      }
      return null;
    }
    function ignore(flags, dict, all) {
      return flag(flags, "KEEPCASE", dict) || all || flag(flags, "FORBIDDENWORD", dict);
    }
  }
});

// ../../node_modules/nspell/lib/correct.js
var require_correct = __commonJS({
  "../../node_modules/nspell/lib/correct.js"(exports, module) {
    "use strict";
    var form = require_form();
    module.exports = correct;
    function correct(value) {
      return Boolean(form(this, value));
    }
  }
});

// ../../node_modules/nspell/lib/util/casing.js
var require_casing = __commonJS({
  "../../node_modules/nspell/lib/util/casing.js"(exports, module) {
    "use strict";
    module.exports = casing;
    function casing(value) {
      var head = exact(value.charAt(0));
      var rest = value.slice(1);
      if (!rest) {
        return head;
      }
      rest = exact(rest);
      if (head === rest) {
        return head;
      }
      if (head === "u" && rest === "l") {
        return "s";
      }
      return null;
    }
    function exact(value) {
      return value === value.toLowerCase() ? "l" : value === value.toUpperCase() ? "u" : null;
    }
  }
});

// ../../node_modules/nspell/lib/suggest.js
var require_suggest = __commonJS({
  "../../node_modules/nspell/lib/suggest.js"(exports, module) {
    "use strict";
    var casing = require_casing();
    var normalize = require_normalize();
    var flag = require_flag();
    var form = require_form();
    module.exports = suggest;
    var push = [].push;
    function suggest(value) {
      var self = this;
      var charAdded = {};
      var suggestions = [];
      var weighted = {};
      var memory;
      var replacement;
      var edits = [];
      var values;
      var index;
      var offset;
      var position;
      var count;
      var otherOffset;
      var otherCharacter;
      var character;
      var group;
      var before;
      var after;
      var upper;
      var insensitive;
      var firstLevel;
      var previous;
      var next;
      var nextCharacter;
      var max;
      var distance;
      var size;
      var normalized;
      var suggestion;
      var currentCase;
      value = normalize(value.trim(), self.conversion.in);
      if (!value || self.correct(value)) {
        return [];
      }
      currentCase = casing(value);
      index = -1;
      while (++index < self.replacementTable.length) {
        replacement = self.replacementTable[index];
        offset = value.indexOf(replacement[0]);
        while (offset > -1) {
          edits.push(value.replace(replacement[0], replacement[1]));
          offset = value.indexOf(replacement[0], offset + 1);
        }
      }
      index = -1;
      while (++index < value.length) {
        character = value.charAt(index);
        before = value.slice(0, index);
        after = value.slice(index + 1);
        insensitive = character.toLowerCase();
        upper = insensitive !== character;
        charAdded = {};
        offset = -1;
        while (++offset < self.flags.KEY.length) {
          group = self.flags.KEY[offset];
          position = group.indexOf(insensitive);
          if (position < 0) {
            continue;
          }
          otherOffset = -1;
          while (++otherOffset < group.length) {
            if (otherOffset !== position) {
              otherCharacter = group.charAt(otherOffset);
              if (charAdded[otherCharacter]) {
                continue;
              }
              charAdded[otherCharacter] = true;
              if (upper) {
                otherCharacter = otherCharacter.toUpperCase();
              }
              edits.push(before + otherCharacter + after);
            }
          }
        }
      }
      index = -1;
      nextCharacter = value.charAt(0);
      values = [""];
      max = 1;
      distance = 0;
      while (++index < value.length) {
        character = nextCharacter;
        nextCharacter = value.charAt(index + 1);
        before = value.slice(0, index);
        replacement = character === nextCharacter ? "" : character + character;
        offset = -1;
        count = values.length;
        while (++offset < count) {
          if (offset <= max) {
            values.push(values[offset] + replacement);
          }
          values[offset] += character;
        }
        if (++distance < 3) {
          max = values.length;
        }
      }
      push.apply(edits, values);
      values = [value];
      replacement = value.toLowerCase();
      if (value === replacement || currentCase === null) {
        values.push(value.charAt(0).toUpperCase() + replacement.slice(1));
      }
      replacement = value.toUpperCase();
      if (value !== replacement) {
        values.push(replacement);
      }
      memory = {
        state: {},
        weighted,
        suggestions
      };
      firstLevel = generate(self, memory, values, edits);
      previous = 0;
      max = Math.min(firstLevel.length, Math.pow(Math.max(15 - value.length, 3), 3));
      size = Math.max(Math.pow(10 - value.length, 3), 1);
      while (!suggestions.length && previous < max) {
        next = previous + size;
        generate(self, memory, firstLevel.slice(previous, next));
        previous = next;
      }
      suggestions.sort(sort);
      values = [];
      normalized = [];
      index = -1;
      while (++index < suggestions.length) {
        suggestion = normalize(suggestions[index], self.conversion.out);
        replacement = suggestion.toLowerCase();
        if (normalized.indexOf(replacement) < 0) {
          values.push(suggestion);
          normalized.push(replacement);
        }
      }
      return values;
      function sort(a, b) {
        return sortWeight(a, b) || sortCasing(a, b) || sortAlpha(a, b);
      }
      function sortWeight(a, b) {
        return weighted[a] === weighted[b] ? 0 : weighted[a] > weighted[b] ? -1 : 1;
      }
      function sortCasing(a, b) {
        var leftCasing = casing(a);
        var rightCasing = casing(b);
        return leftCasing === rightCasing ? 0 : leftCasing === currentCase ? -1 : rightCasing === currentCase ? 1 : void 0;
      }
      function sortAlpha(a, b) {
        return a.localeCompare(b);
      }
    }
    function generate(context, memory, words, edits) {
      var characters = context.flags.TRY;
      var data = context.data;
      var flags = context.flags;
      var result = [];
      var index = -1;
      var word;
      var before;
      var character;
      var nextCharacter;
      var nextAfter;
      var nextNextAfter;
      var nextUpper;
      var currentCase;
      var position;
      var after;
      var upper;
      var inject;
      var offset;
      if (edits) {
        while (++index < edits.length) {
          check(edits[index], true);
        }
      }
      index = -1;
      while (++index < words.length) {
        word = words[index];
        before = "";
        character = "";
        nextCharacter = word.charAt(0);
        nextAfter = word;
        nextNextAfter = word.slice(1);
        nextUpper = nextCharacter.toLowerCase() !== nextCharacter;
        currentCase = casing(word);
        position = -1;
        while (++position <= word.length) {
          before += character;
          after = nextAfter;
          nextAfter = nextNextAfter;
          nextNextAfter = nextAfter.slice(1);
          character = nextCharacter;
          nextCharacter = word.charAt(position + 1);
          upper = nextUpper;
          if (nextCharacter) {
            nextUpper = nextCharacter.toLowerCase() !== nextCharacter;
          }
          if (nextAfter && upper !== nextUpper) {
            check(before + switchCase(nextAfter));
            check(
              before + switchCase(nextCharacter) + switchCase(character) + nextNextAfter
            );
          }
          check(before + nextAfter);
          if (nextAfter) {
            check(before + nextCharacter + character + nextNextAfter);
          }
          offset = -1;
          while (++offset < characters.length) {
            inject = characters[offset];
            if (upper && inject !== inject.toUpperCase()) {
              if (currentCase !== "s") {
                check(before + inject + after);
                check(before + inject + nextAfter);
              }
              inject = inject.toUpperCase();
              check(before + inject + after);
              check(before + inject + nextAfter);
            } else {
              check(before + inject + after);
              check(before + inject + nextAfter);
            }
          }
        }
      }
      return result;
      function check(value, double) {
        var state = memory.state[value];
        var corrected;
        if (state !== Boolean(state)) {
          result.push(value);
          corrected = form(context, value);
          state = corrected && !flag(flags, "NOSUGGEST", data[corrected]);
          memory.state[value] = state;
          if (state) {
            memory.weighted[value] = double ? 10 : 0;
            memory.suggestions.push(value);
          }
        }
        if (state) {
          memory.weighted[value]++;
        }
      }
      function switchCase(fragment) {
        var first = fragment.charAt(0);
        return (first.toLowerCase() === first ? first.toUpperCase() : first.toLowerCase()) + fragment.slice(1);
      }
    }
  }
});

// ../../node_modules/nspell/lib/spell.js
var require_spell = __commonJS({
  "../../node_modules/nspell/lib/spell.js"(exports, module) {
    "use strict";
    var form = require_form();
    var flag = require_flag();
    module.exports = spell;
    function spell(word) {
      var self = this;
      var value = form(self, word, true);
      return {
        correct: self.correct(word),
        forbidden: Boolean(
          value && flag(self.flags, "FORBIDDENWORD", self.data[value])
        ),
        warn: Boolean(value && flag(self.flags, "WARN", self.data[value]))
      };
    }
  }
});

// ../../node_modules/nspell/lib/util/apply.js
var require_apply = __commonJS({
  "../../node_modules/nspell/lib/util/apply.js"(exports, module) {
    "use strict";
    module.exports = apply;
    function apply(value, rule, rules, words) {
      var index = -1;
      var entry;
      var next;
      var continuationRule;
      var continuation;
      var position;
      while (++index < rule.entries.length) {
        entry = rule.entries[index];
        continuation = entry.continuation;
        position = -1;
        if (!entry.match || entry.match.test(value)) {
          next = entry.remove ? value.replace(entry.remove, "") : value;
          next = rule.type === "SFX" ? next + entry.add : entry.add + next;
          words.push(next);
          if (continuation && continuation.length) {
            while (++position < continuation.length) {
              continuationRule = rules[continuation[position]];
              if (continuationRule) {
                apply(next, continuationRule, rules, words);
              }
            }
          }
        }
      }
      return words;
    }
  }
});

// ../../node_modules/nspell/lib/util/add.js
var require_add = __commonJS({
  "../../node_modules/nspell/lib/util/add.js"(exports, module) {
    "use strict";
    var apply = require_apply();
    module.exports = add;
    var push = [].push;
    var NO_RULES = [];
    function addRules(dict, word, rules) {
      var curr = dict[word];
      if (word in dict) {
        if (curr === NO_RULES) {
          dict[word] = rules.concat();
        } else {
          push.apply(curr, rules);
        }
      } else {
        dict[word] = rules.concat();
      }
    }
    function add(dict, word, codes, options) {
      var position = -1;
      var rule;
      var offset;
      var subposition;
      var suboffset;
      var combined;
      var newWords;
      var otherNewWords;
      if (!("NEEDAFFIX" in options.flags) || codes.indexOf(options.flags.NEEDAFFIX) < 0) {
        addRules(dict, word, codes);
      }
      while (++position < codes.length) {
        rule = options.rules[codes[position]];
        if (codes[position] in options.compoundRuleCodes) {
          options.compoundRuleCodes[codes[position]].push(word);
        }
        if (rule) {
          newWords = apply(word, rule, options.rules, []);
          offset = -1;
          while (++offset < newWords.length) {
            if (!(newWords[offset] in dict)) {
              dict[newWords[offset]] = NO_RULES;
            }
            if (rule.combineable) {
              subposition = position;
              while (++subposition < codes.length) {
                combined = options.rules[codes[subposition]];
                if (combined && combined.combineable && rule.type !== combined.type) {
                  otherNewWords = apply(
                    newWords[offset],
                    combined,
                    options.rules,
                    []
                  );
                  suboffset = -1;
                  while (++suboffset < otherNewWords.length) {
                    if (!(otherNewWords[suboffset] in dict)) {
                      dict[otherNewWords[suboffset]] = NO_RULES;
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
});

// ../../node_modules/nspell/lib/add.js
var require_add2 = __commonJS({
  "../../node_modules/nspell/lib/add.js"(exports, module) {
    "use strict";
    var push = require_add();
    module.exports = add;
    var NO_CODES = [];
    function add(value, model) {
      var self = this;
      push(self.data, value, self.data[model] || NO_CODES, self);
      return self;
    }
  }
});

// ../../node_modules/nspell/lib/remove.js
var require_remove = __commonJS({
  "../../node_modules/nspell/lib/remove.js"(exports, module) {
    "use strict";
    module.exports = remove;
    function remove(value) {
      var self = this;
      delete self.data[value];
      return self;
    }
  }
});

// ../../node_modules/nspell/lib/word-characters.js
var require_word_characters = __commonJS({
  "../../node_modules/nspell/lib/word-characters.js"(exports, module) {
    "use strict";
    module.exports = wordCharacters;
    function wordCharacters() {
      return this.flags.WORDCHARS || null;
    }
  }
});

// ../../node_modules/nspell/lib/util/dictionary.js
var require_dictionary = __commonJS({
  "../../node_modules/nspell/lib/util/dictionary.js"(exports, module) {
    "use strict";
    var parseCodes = require_rule_codes();
    var add = require_add();
    module.exports = parse;
    var whiteSpaceExpression = /\s/g;
    function parse(buf, options, dict) {
      var value = buf.toString("utf8");
      var last = value.indexOf("\n") + 1;
      var index = value.indexOf("\n", last);
      while (index > -1) {
        if (value.charCodeAt(last) !== 9) {
          parseLine(value.slice(last, index), options, dict);
        }
        last = index + 1;
        index = value.indexOf("\n", last);
      }
      parseLine(value.slice(last), options, dict);
    }
    function parseLine(line, options, dict) {
      var slashOffset = line.indexOf("/");
      var hashOffset = line.indexOf("#");
      var codes = "";
      var word;
      var result;
      while (slashOffset > -1 && line.charCodeAt(slashOffset - 1) === 92) {
        line = line.slice(0, slashOffset - 1) + line.slice(slashOffset);
        slashOffset = line.indexOf("/", slashOffset);
      }
      if (hashOffset > -1) {
        if (slashOffset > -1 && slashOffset < hashOffset) {
          word = line.slice(0, slashOffset);
          whiteSpaceExpression.lastIndex = slashOffset + 1;
          result = whiteSpaceExpression.exec(line);
          codes = line.slice(slashOffset + 1, result ? result.index : void 0);
        } else {
          word = line.slice(0, hashOffset);
        }
      } else if (slashOffset > -1) {
        word = line.slice(0, slashOffset);
        codes = line.slice(slashOffset + 1);
      } else {
        word = line;
      }
      word = word.trim();
      if (word) {
        add(dict, word, parseCodes(options.flags, codes.trim()), options);
      }
    }
  }
});

// ../../node_modules/nspell/lib/dictionary.js
var require_dictionary2 = __commonJS({
  "../../node_modules/nspell/lib/dictionary.js"(exports, module) {
    "use strict";
    var parse = require_dictionary();
    module.exports = add;
    function add(buf) {
      var self = this;
      var index = -1;
      var rule;
      var source;
      var character;
      var offset;
      parse(buf, self, self.data);
      while (++index < self.compoundRules.length) {
        rule = self.compoundRules[index];
        source = "";
        offset = -1;
        while (++offset < rule.length) {
          character = rule.charAt(offset);
          source += self.compoundRuleCodes[character].length ? "(?:" + self.compoundRuleCodes[character].join("|") + ")" : character;
        }
        self.compoundRules[index] = new RegExp(source, "i");
      }
      return self;
    }
  }
});

// ../../node_modules/nspell/lib/personal.js
var require_personal = __commonJS({
  "../../node_modules/nspell/lib/personal.js"(exports, module) {
    "use strict";
    module.exports = add;
    function add(buf) {
      var self = this;
      var lines = buf.toString("utf8").split("\n");
      var index = -1;
      var line;
      var forbidden;
      var word;
      var flag;
      if (self.flags.FORBIDDENWORD === void 0) self.flags.FORBIDDENWORD = false;
      flag = self.flags.FORBIDDENWORD;
      while (++index < lines.length) {
        line = lines[index].trim();
        if (!line) {
          continue;
        }
        line = line.split("/");
        word = line[0];
        forbidden = word.charAt(0) === "*";
        if (forbidden) {
          word = word.slice(1);
        }
        self.add(word, line[1]);
        if (forbidden) {
          self.data[word].push(flag);
        }
      }
      return self;
    }
  }
});

// ../../node_modules/nspell/lib/index.js
var require_lib = __commonJS({
  "../../node_modules/nspell/lib/index.js"(exports, module) {
    "use strict";
    var buffer = require_is_buffer();
    var affix = require_affix();
    module.exports = NSpell;
    var proto = NSpell.prototype;
    proto.correct = require_correct();
    proto.suggest = require_suggest();
    proto.spell = require_spell();
    proto.add = require_add2();
    proto.remove = require_remove();
    proto.wordCharacters = require_word_characters();
    proto.dictionary = require_dictionary2();
    proto.personal = require_personal();
    function NSpell(aff, dic) {
      var index = -1;
      var dictionaries;
      if (!(this instanceof NSpell)) {
        return new NSpell(aff, dic);
      }
      if (typeof aff === "string" || buffer(aff)) {
        if (typeof dic === "string" || buffer(dic)) {
          dictionaries = [{ dic }];
        }
      } else if (aff) {
        if ("length" in aff) {
          dictionaries = aff;
          aff = aff[0] && aff[0].aff;
        } else {
          if (aff.dic) {
            dictionaries = [aff];
          }
          aff = aff.aff;
        }
      }
      if (!aff) {
        throw new Error("Missing `aff` in dictionary");
      }
      aff = affix(aff);
      this.data = /* @__PURE__ */ Object.create(null);
      this.compoundRuleCodes = aff.compoundRuleCodes;
      this.replacementTable = aff.replacementTable;
      this.conversion = aff.conversion;
      this.compoundRules = aff.compoundRules;
      this.rules = aff.rules;
      this.flags = aff.flags;
      if (dictionaries) {
        while (++index < dictionaries.length) {
          if (dictionaries[index].dic) {
            this.dictionary(dictionaries[index].dic);
          }
        }
      }
    }
  }
});

// src/server.ts
import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { LocalLinter, Dialect } from "harper.js";
import { binary } from "harper.js/binary";
import * as ort from "onnxruntime-web/wasm";
import { AutoTokenizer, env as env2 } from "@huggingface/transformers";

// ../../packages/core/dist/pdf/header.js
function pageLines(doc, page) {
  const rows = /* @__PURE__ */ new Map();
  for (let i = 0; i < doc.text.length; i++) {
    const b = doc.boxes[i];
    if (!b || b.page !== page)
      continue;
    const key = Math.round((b.y0 + b.y1) / 2 / 3);
    const r = rows.get(key) ?? { chars: [], sizes: [], y: (b.y0 + b.y1) / 2, x: [] };
    r.chars.push(doc.text[i]);
    r.sizes.push(Math.abs(b.y1 - b.y0));
    r.x.push(b.x0);
    rows.set(key, r);
  }
  return [...rows.values()].sort((a, b) => a.y - b.y).map((r) => {
    const order = r.x.map((x, k) => [x, k]).sort((a, b) => a[0] - b[0]).map(([, k]) => k);
    const s = [...r.sizes].sort((a, b) => a - b);
    return { text: order.map((k) => r.chars[k]).join("").replace(/\s+/g, " ").trim(), size: s[Math.floor(s.length / 2)], y: r.y };
  }).filter((l) => l.text);
}
var latin = (s) => (s.match(/[A-Za-z]/g)?.length ?? 0) / Math.max(1, s.replace(/\s/g, "").length);
var NOT_TITLE = /^(abstract|keywords?|introduction|background|methods?|materials and methods|results|discussion|conclusions?|references|original (article|research)|research article|review|case report|received|accepted|doi|https?:|www\.|volume|vol\.|issue|issn|©|copyright)/i;
function articleHeader(doc) {
  const lines = pageLines(doc, 1);
  if (!lines.length)
    return { title: "", authors: "" };
  const height = doc.pageSizes[0]?.height ?? Math.max(...lines.map((l) => l.y));
  const cand = lines.filter((l) => l.y < height * 0.6 && latin(l.text) > 0.7 && /[A-Za-z]{3,}/.test(l.text) && !NOT_TITLE.test(l.text));
  if (!cand.length)
    return { title: "", authors: "" };
  const big = Math.max(...cand.map((l) => l.size));
  const sizes = lines.map((l) => l.size).sort((a, b) => a - b);
  if (big < sizes[Math.floor(sizes.length / 2)] * 1.15)
    return { title: "", authors: "" };
  const first = lines.indexOf(cand.find((l) => l.size >= big * 0.92));
  const title = [];
  let k = first;
  for (; k < lines.length && title.length < 4; k++) {
    const l = lines[k];
    if (l.size < big * 0.92 || latin(l.text) < 0.7)
      break;
    title.push(l.text);
  }
  let authors = "";
  for (let j = k; j < Math.min(lines.length, k + 3); j++) {
    const t2 = lines[j].text;
    if (NOT_TITLE.test(t2) || latin(t2) < 0.7 || /\b(department|faculty|university|hospital|college|school|institute|dept)\b/i.test(t2))
      break;
    const clean = t2.replace(/[*†‡§¶#]+/g, "").replace(/(?<=[A-Za-z])\d+(?:,\d+)*/g, "").replace(/\s*,\s*/g, ", ").replace(/\s+/g, " ").trim();
    const names = clean.split(/,\s*|\s+and\s+|\s*&\s*/).filter(Boolean);
    if (names.length && names.every((n) => /^[A-Z][\p{L}'’.-]*(?:\s+[\p{L}'’.-]+){0,4}$/u.test(n.trim()))) {
      authors = names.map((n) => n.trim()).join(", ");
      break;
    }
  }
  const t = title.join(" ").replace(/\s+/g, " ").replace(/\s+([:,.;])/g, "$1").replace(/^(?:[A-Z]{2,}\s+){1,3}(?=[A-Z][a-z])/, "").trim();
  const words = t.split(/\s+/).length;
  return { title: words >= 2 && words <= 40 ? t : "", authors };
}

// ../../packages/core/dist/classify.js
var HARPER = {
  Spelling: { mqm: "linguistic/spelling", level: 1, severity: "minor" },
  Typo: { mqm: "linguistic/spelling", level: 1, severity: "minor" },
  BoundaryError: { mqm: "linguistic/spelling", level: 1, severity: "minor" },
  Punctuation: { mqm: "linguistic/punctuation", level: 1, severity: "minor" },
  Formatting: { mqm: "linguistic/punctuation", level: 1, severity: "minor" },
  Capitalization: { mqm: "linguistic/capitalization", level: 1, severity: "minor" },
  Repetition: { mqm: "linguistic/grammar", level: 1, severity: "minor" },
  Grammar: { mqm: "linguistic/grammar", level: 2, severity: "major" },
  Agreement: { mqm: "linguistic/agreement", level: 2, severity: "major" },
  WordChoice: { mqm: "linguistic/grammar", level: 2, severity: "minor" },
  Usage: { mqm: "linguistic/grammar", level: 2, severity: "minor" },
  Eggcorn: { mqm: "linguistic/grammar", level: 2, severity: "major" },
  Malapropism: { mqm: "linguistic/grammar", level: 2, severity: "major" },
  Regionalism: { mqm: "locale/convention", level: 2, severity: "minor" },
  Miscellaneous: { mqm: "linguistic/grammar", level: 2, severity: "minor" },
  Style: { mqm: "style/awkward", level: 3, severity: "neutral" },
  Readability: { mqm: "style/awkward", level: 3, severity: "neutral" },
  Redundancy: { mqm: "style/awkward", level: 3, severity: "neutral" },
  Enhancement: { mqm: "style/awkward", level: 3, severity: "neutral" }
};
function classifyHarper(kind, problem, suggestion) {
  const c = HARPER[kind] ?? { mqm: "linguistic/grammar", level: 2, severity: "minor" };
  const code = `harper.${kind.charAt(0).toLowerCase()}${kind.slice(1)}`;
  return { ...c, code, params: { problem, suggestion: suggestion ?? "" } };
}
var ARTICLES = /* @__PURE__ */ new Set(["a", "an", "the"]);
var PUNCT = /^[^\sA-Za-z0-9]+$/;
function classifyGector(tag, problem, suggestion) {
  const p = { problem, suggestion };
  if (tag === "$DELETE") {
    return PUNCT.test(problem) ? { mqm: "linguistic/punctuation", level: 1, severity: "minor", code: "gector.deletePunct", params: p } : { mqm: "linguistic/grammar", level: 2, severity: "minor", code: "gector.delete", params: p };
  }
  if (tag.startsWith("$APPEND_")) {
    const add = tag.slice("$APPEND_".length);
    return PUNCT.test(add) ? { mqm: "linguistic/punctuation", level: 1, severity: "minor", code: "gector.appendPunct", params: { ...p, add } } : {
      mqm: "linguistic/grammar",
      level: 2,
      severity: ARTICLES.has(add.toLowerCase()) ? "minor" : "major",
      code: ARTICLES.has(add.toLowerCase()) ? "gector.missingArticle" : "gector.missingWord",
      params: { ...p, add }
    };
  }
  if (tag.startsWith("$REPLACE_")) {
    const to = tag.slice("$REPLACE_".length);
    if (to.toLowerCase() === problem.toLowerCase())
      return { mqm: "linguistic/capitalization", level: 1, severity: "minor", code: "gector.case", params: p };
    if (PUNCT.test(to) || PUNCT.test(problem))
      return { mqm: "linguistic/punctuation", level: 1, severity: "minor", code: "gector.replacePunct", params: p };
    if (ARTICLES.has(to.toLowerCase()) && ARTICLES.has(problem.toLowerCase()))
      return { mqm: "linguistic/grammar", level: 2, severity: "minor", code: "gector.article", params: p };
    return { mqm: "linguistic/grammar", level: 2, severity: "major", code: "gector.replace", params: p };
  }
  if (tag.startsWith("$TRANSFORM_CASE"))
    return { mqm: "linguistic/capitalization", level: 1, severity: "minor", code: "gector.case", params: p };
  if (tag.startsWith("$TRANSFORM_AGREEMENT"))
    return { mqm: "linguistic/agreement", level: 2, severity: "major", code: "gector.number", params: p };
  if (tag.startsWith("$TRANSFORM_VERB"))
    return { mqm: "linguistic/word-form", level: 2, severity: "major", code: "gector.verbForm", params: p };
  if (tag.startsWith("$MERGE") || tag.startsWith("$TRANSFORM_SPLIT"))
    return { mqm: "linguistic/spelling", level: 1, severity: "minor", code: "gector.wordBoundary", params: p };
  return { mqm: "linguistic/grammar", level: 2, severity: "minor", code: "gector.other", params: p };
}

// ../../packages/core/dist/engines/harper.js
async function tuneHarper(linter) {
  try {
    const cfg = await linter.getLintConfig();
    await linter.setLintConfig({ ...cfg, LongSentences: false });
  } catch {
  }
}
async function runHarper(linter, text, live = false) {
  const lints = await linter.lint(text);
  return lints.map((l) => {
    const { start, end } = l.span();
    const problem = text.slice(start, end);
    let suggestions = l.suggestions().map((s) => {
      const kind = s.kind?.();
      return kind === 2 ? problem + s.get_replacement_text() : kind === 1 ? "" : s.get_replacement_text();
    }).slice(0, 8);
    if (suggestions.length > 1 && /^[A-Za-z]+$/.test(problem)) {
      const sorted = (w) => w.toLowerCase().split("").sort().join("");
      const key = sorted(problem);
      suggestions = suggestions.map((w, k) => ({ w, k, d: damerau(problem.toLowerCase(), w.toLowerCase()), same: sorted(w) === key ? 0 : 1 })).sort((x, y) => x.d - y.d || x.same - y.same || x.k - y.k).map((x) => x.w);
    }
    suggestions = suggestions.slice(0, 3);
    if (/^\.\.$/.test(problem))
      suggestions = ["."];
    const c = classifyHarper(l.lint_kind(), problem, suggestions[0]);
    return {
      start,
      end,
      problem,
      suggestions,
      code: c.code,
      params: c.params,
      engineMessage: l.message(),
      source: "harper",
      mqm: c.mqm,
      level: c.level,
      severity: c.severity
    };
  }).filter((f) => !(f.code === "harper.spelling" && /^(dr|mr|mrs|ms|prof)$/i.test(f.problem))).map((f) => {
    if (!live || !/^[A-Za-z]+$/.test(f.problem))
      return f;
    const keep = f.suggestions.filter((x) => !(/\s/.test(x) && x.replace(/\s+/g, "").toLowerCase() === f.problem.toLowerCase()));
    return keep.length === f.suggestions.length ? f : { ...f, suggestions: keep, code: "harper.spelling", mqm: "linguistic/spelling" };
  }).filter((f) => !(f.suggestions[0] && /\s/.test(f.suggestions[0]) && /^[A-Za-z]+$/.test(f.problem) && f.suggestions[0].replace(/\s+/g, "").toLowerCase() === f.problem.toLowerCase())).filter((f) => !(f.code === "harper.miscellaneous" && f.suggestions.length === 0)).filter((f) => !(f.code === "harper.wordChoice" && /\s/.test(f.problem) && f.suggestions[0]?.toLowerCase() === f.problem.replace(/\s+/g, "").toLowerCase() && f.suggestions[0].toLowerCase() !== "cannot"));
}
function damerau(a, b) {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++)
    d[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1])
        d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
  }
  return d[a.length][b.length];
}

// ../../packages/core/dist/engines/gector.js
var TOKEN = /[A-Za-z]+?(?=n't\b)|n't\b|'(?:s|re|ll|ve|d|m)\b|[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*|[^\sA-Za-z0-9]/g;
var SENT = /[^.!?]+(?:[.!?]+["'”]?|$)/g;
function sentences(text) {
  const out = [];
  for (const m of text.matchAll(SENT)) {
    const base2 = m.index ?? 0;
    const toks = [];
    for (const w of m[0].matchAll(TOKEN))
      toks.push({ t: w[0], s: base2 + (w.index ?? 0), e: base2 + (w.index ?? 0) + w[0].length });
    if (toks.length)
      out.push(toks);
  }
  return out;
}
var Gector = class {
  deps;
  keepId;
  verbDecode = /* @__PURE__ */ new Map();
  constructor(deps) {
    this.deps = deps;
    const l = deps.labels.id2label;
    this.keepId = Number(Object.keys(l).find((k) => l[k] === deps.labels.keep_label));
    if (deps.verbVocab) {
      for (const line of deps.verbVocab.split("\n")) {
        const [words, tags] = line.trim().split(":");
        if (!words || !tags)
          continue;
        const [w1, w2] = words.split("_");
        const key = `${w1}_${tags}`;
        if (!this.verbDecode.has(key))
          this.verbDecode.set(key, w2);
      }
    }
  }
  encodeWords(words) {
    const ids = [], wordIds = [];
    words.forEach((w, wi) => {
      const t = this.deps.tokenizer.encode(w.startsWith("$") ? w : " " + w, { add_special_tokens: false });
      for (const x of t) {
        ids.push(x);
        wordIds.push(wi);
      }
    });
    const n = this.deps.labels.max_length;
    return { ids: ids.slice(0, n), wordIds: wordIds.slice(0, n) };
  }
  /** The model's probability for each tag of the last run (before the keep bias). */
  lastProbs = [];
  /** One tag per token for every sentence. */
  async tag(sents, keepConfidence = 0.6, batch = 16, onBatch) {
    const { ort: ort2, session, labels } = this.deps;
    const order = sents.map((_, i) => i).sort((a, b) => sents[a].length - sents[b].length);
    const out = new Array(sents.length);
    this.lastProbs = new Array(sents.length);
    const cost = (b) => {
      const idx = order.slice(b, b + batch);
      return idx.length * Math.max(...idx.map((i) => sents[i].length));
    };
    let totalWork = 0;
    for (let b = 0; b < order.length; b += batch)
      totalWork += cost(b);
    let doneWork = 0;
    for (let b = 0; b < order.length; b += batch) {
      const idx = order.slice(b, b + batch);
      const enc = idx.map((i) => this.encodeWords(sents[i]));
      const T = Math.max(1, ...enc.map((e) => e.ids.length));
      const ids = new BigInt64Array(idx.length * T).fill(1n);
      const mask = new BigInt64Array(idx.length * T);
      enc.forEach((e, r) => e.ids.forEach((x, j) => {
        ids[r * T + j] = BigInt(x);
        mask[r * T + j] = 1n;
      }));
      const res = await session.run({
        input_ids: new ort2.Tensor("int64", ids, [idx.length, T]),
        attention_mask: new ort2.Tensor("int64", mask, [idx.length, T])
      });
      const L = res.logits_labels.dims[2];
      const ll = res.logits_labels.data;
      enc.forEach((e, r) => {
        const tags = [];
        const probs = [];
        e.wordIds.forEach((w, j) => {
          if (j > 0 && e.wordIds[j - 1] === w)
            return;
          const o = (r * T + j) * L;
          let mx = -Infinity;
          for (let k = 0; k < L; k++)
            mx = Math.max(mx, ll[o + k]);
          let sum = 0;
          const p = new Float64Array(L);
          for (let k = 0; k < L; k++) {
            p[k] = Math.exp(ll[o + k] - mx);
            sum += p[k];
          }
          let best = 0;
          const raw2 = new Float64Array(L);
          for (let k = 0; k < L; k++) {
            p[k] /= sum;
            raw2[k] = p[k];
            if (k === this.keepId)
              p[k] += keepConfidence;
            if (p[k] > p[best])
              best = k;
          }
          tags.push(labels.id2label[String(best)]);
          probs.push(raw2[best]);
        });
        out[idx[r]] = tags;
        this.lastProbs[idx[r]] = probs;
      });
      doneWork += cost(b);
      onBatch?.(doneWork, totalWork);
    }
    return out;
  }
  suggestion(tag, word) {
    if (tag === "$DELETE")
      return "";
    if (tag.startsWith("$REPLACE_"))
      return tag.slice(9);
    if (tag.startsWith("$APPEND_")) {
      const add = tag.slice(8);
      return /^(['’][a-z]*|n['’]t|[,.;:!?%)\]])$/i.test(add) ? word + add : `${word} ${add}`;
    }
    if (tag === "$TRANSFORM_CASE_CAPITAL")
      return word.charAt(0).toUpperCase() + word.slice(1);
    if (tag === "$TRANSFORM_CASE_LOWER")
      return word.toLowerCase();
    if (tag === "$TRANSFORM_CASE_UPPER")
      return word.toUpperCase();
    if (tag.startsWith("$TRANSFORM_AGREEMENT_PLURAL"))
      return word + "s";
    if (tag.startsWith("$TRANSFORM_AGREEMENT_SINGULAR"))
      return word.endsWith("s") ? word.slice(0, -1) : word;
    if (tag.startsWith("$TRANSFORM_VERB_"))
      return this.verbDecode.get(`${word}_${tag.slice(16)}`) ?? word;
    if (tag === "$MERGE_HYPHEN")
      return `${word}-`;
    return word;
  }
  async lint(text, keepConfidence = 0.6, onProgress) {
    const sents = sentences(text);
    const tags = await this.tag(sents.map((s) => ["$START", ...s.map((x) => x.t)]), keepConfidence, 1, (d, t) => onProgress?.(d, t));
    const out = [];
    sents.forEach((toks, si) => {
      tags[si].forEach((tag, i) => {
        if (tag === "$KEEP" || tag === "<OOV>" || tag === "<PAD>")
          return;
        if (i > toks.length)
          return;
        if ((tag === "$TRANSFORM_CASE_CAPITAL" || tag === "$TRANSFORM_CASE_UPPER") && i > 1)
          return;
        const tk = toks[Math.max(0, i - 1)];
        const sug = i === 0 && tag.startsWith("$APPEND_") ? `${tag.slice(8)} ${tk.t}` : this.suggestion(tag, tk.t);
        if (sug === tk.t)
          return;
        const c = classifyGector(tag, tk.t, sug);
        out.push({
          start: tk.s,
          end: tk.e,
          problem: text.slice(tk.s, tk.e),
          suggestions: [sug],
          code: c.code,
          params: { ...c.params, p: (this.lastProbs[si]?.[i] ?? 1).toFixed(3) },
          engineMessage: tag,
          source: "gector",
          mqm: c.mqm,
          level: c.level,
          severity: c.severity
        });
      });
    });
    return out;
  }
};

// ../../packages/core/dist/rules/consistency.js
var US_UK = [
  ["color", "colour"],
  ["colors", "colours"],
  ["colored", "coloured"],
  ["behavior", "behaviour"],
  ["behaviors", "behaviours"],
  ["favor", "favour"],
  ["favorite", "favourite"],
  ["honor", "honour"],
  ["humor", "humour"],
  ["labor", "labour"],
  ["neighbor", "neighbour"],
  ["center", "centre"],
  ["centers", "centres"],
  ["centered", "centred"],
  ["fiber", "fibre"],
  ["liter", "litre"],
  ["meter", "metre"],
  ["theater", "theatre"],
  ["defense", "defence"],
  ["offense", "offence"],
  ["license", "licence"],
  ["practice", "practise"],
  ["analyze", "analyse"],
  ["analyzed", "analysed"],
  ["paralyze", "paralyse"],
  ["catalog", "catalogue"],
  ["dialog", "dialogue"],
  ["traveled", "travelled"],
  ["traveling", "travelling"],
  ["traveler", "traveller"],
  ["canceled", "cancelled"],
  ["labeled", "labelled"],
  ["modeling", "modelling"],
  ["fulfill", "fulfil"],
  ["enroll", "enrol"],
  ["gray", "grey"],
  ["aluminum", "aluminium"],
  ["tumor", "tumour"],
  ["anemia", "anaemia"],
  ["anesthesia", "anaesthesia"],
  ["hemorrhage", "haemorrhage"],
  ["edema", "oedema"],
  ["esophagus", "oesophagus"],
  ["pediatric", "paediatric"],
  ["orthopedic", "orthopaedic"],
  ["program", "programme"],
  ["programs", "programmes"],
  ["gynecology", "gynaecology"],
  ["estrogen", "oestrogen"]
];
var usToUk = new Map(US_UK);
var ukToUs = new Map(US_UK.map(([a, b]) => [b, a]));
var UK_KEEP_US = /* @__PURE__ */ new Set(["program", "programs", "practice", "license"]);
function isDialectVariant(word) {
  const w = word.toLowerCase();
  return ukToUs.has(w) || usToUk.has(w);
}
function dialectEvidence(text) {
  let uk = 0, us = 0;
  for (const m of text.matchAll(/[A-Za-z]+/g)) {
    const w = m[0].toLowerCase();
    if (ukToUs.has(w) && !UK_KEEP_US.has(ukToUs.get(w)))
      uk++;
    else if (usToUk.has(w) && !UK_KEEP_US.has(w))
      us++;
  }
  for (const m of text.matchAll(IZE)) {
    const stem = m[1];
    const asIse = `${stem}ise`.toLowerCase();
    if (ISE_ONLY.has(asIse) || [...ISE_ONLY].some((b) => asIse.endsWith(b)) || stem.length < 3)
      continue;
    if (m[2] === "is")
      uk++;
    else
      us++;
  }
  return { dialect: uk > us ? "uk" : "us", uk, us };
}
var IZE = /\b([A-Za-z]{3,}?)(iz|is)(e|es|ed|ing|ation|ations)\b/g;
var ISE_ONLY = /* @__PURE__ */ new Set([
  "advertise",
  "advise",
  "arise",
  "comprise",
  "compromise",
  "concise",
  "demise",
  "despise",
  "devise",
  "disguise",
  "enterprise",
  "excise",
  "exercise",
  "expertise",
  "franchise",
  "improvise",
  "merchandise",
  "precise",
  "premise",
  "revise",
  "rise",
  "supervise",
  "surmise",
  "surprise",
  "televise",
  "wise",
  "promise",
  "noise",
  "raise",
  "praise",
  "poise",
  "cruise",
  "chemise",
  "paradise",
  "treatise",
  "otherwise",
  "likewise",
  "clockwise",
  "concise",
  "incise",
  "circumcise",
  "reprise",
  "size",
  "prize",
  "seize",
  "capsize",
  "baize"
]);
function base(word) {
  return word.toLowerCase();
}
function caseLike(src, to) {
  return src[0] === src[0].toUpperCase() ? to.charAt(0).toUpperCase() + to.slice(1) : to;
}
function finding(text, start, end, suggestion, code, params) {
  return {
    start,
    end,
    problem: text.slice(start, end),
    suggestions: [suggestion],
    code,
    params,
    source: "consistency",
    mqm: "style/inconsistent",
    level: 2,
    severity: "minor"
  };
}
function dialectRule(text, dialect) {
  const out = [];
  const british = dialect === "uk" || dialect === "au";
  for (const m of text.matchAll(/[A-Za-z]+/g)) {
    const w = m[0], lw = base(w), s = m.index ?? 0;
    if (/^[A-Z]/.test(w) && (/^[^A-Za-z.!?]{1,3}[A-Z]/.test(text.slice(s + w.length, s + w.length + 4)) || /[A-Z][a-z]*[^A-Za-z.!?]{1,3}$/.test(text.slice(Math.max(0, s - 25), s))))
      continue;
    if (british) {
      const uk = usToUk.get(lw);
      if (uk && !UK_KEEP_US.has(lw))
        out.push(finding(text, s, s + w.length, caseLike(w, uk), "consistency.dialect", { problem: w, suggestion: caseLike(w, uk), dialect }));
    } else {
      const us = ukToUs.get(lw);
      if (us)
        out.push(finding(text, s, s + w.length, caseLike(w, us), "consistency.dialect", { problem: w, suggestion: caseLike(w, us), dialect }));
    }
  }
  const ize = [], ise = [];
  for (const m of text.matchAll(IZE)) {
    const w = m[0], stem = m[1], s = m.index ?? 0;
    const asIse = `${stem}ise`.toLowerCase(), asIze = `${stem}ize`.toLowerCase();
    if (ISE_ONLY.has(asIse) || [...ISE_ONLY].some((b) => asIse.endsWith(b)) || stem.length < 3)
      continue;
    const other = m[2] === "iz" ? `${stem}is${m[3]}` : `${stem}iz${m[3]}`;
    (m[2] === "iz" ? ize : ise).push([s, s + w.length, w, other]);
    void asIze;
  }
  if (dialect === "us" || dialect === "ca") {
    for (const [s, e, w, other] of ise)
      out.push(finding(text, s, e, other, "consistency.dialect", { problem: w, suggestion: other, dialect }));
  } else if (ize.length && ise.length) {
    const minority = ize.length < ise.length ? ize : ise;
    for (const [s, e, w, other] of minority)
      out.push(finding(text, s, e, other, "consistency.izeIse", { problem: w, suggestion: other }));
  }
  return out;
}
var FUNCTION_WORDS = /* @__PURE__ */ new Set([
  "that",
  "is",
  "are",
  "the",
  "a",
  "an",
  "and",
  "or",
  "of",
  "to",
  "in",
  "on",
  "for",
  "which",
  "who",
  "it",
  "this",
  "these",
  "those",
  "was",
  "were",
  "be",
  "by",
  "with",
  "as",
  "at",
  "from",
  "but"
]);
function variantRule(text) {
  const out = [];
  const forms = /* @__PURE__ */ new Map();
  const add = (key, form, s, e, w) => {
    if (!forms.has(key))
      forms.set(key, /* @__PURE__ */ new Map());
    const f = forms.get(key);
    if (!f.has(form))
      f.set(form, []);
    f.get(form).push([s, e, w]);
  };
  for (const m of text.matchAll(/\b([A-Za-z]+)-([A-Za-z]+)\b/g)) {
    const a = m[1].toLowerCase(), b = m[2].toLowerCase(), s = m.index ?? 0;
    if (FUNCTION_WORDS.has(a) || FUNCTION_WORDS.has(b))
      continue;
    add(a + b, "hyphen", s, s + m[0].length, m[0]);
  }
  const keys = new Set(forms.keys());
  for (const m of text.matchAll(/\b([A-Za-z]+) ([A-Za-z]+)\b/g)) {
    const k = (m[1] + m[2]).toLowerCase();
    if (keys.has(k))
      add(k, "open", m.index ?? 0, (m.index ?? 0) + m[0].length, m[0]);
  }
  for (const m of text.matchAll(/\b[A-Za-z]{4,}\b/g)) {
    const k = m[0].toLowerCase();
    if (keys.has(k))
      add(k, "closed", m.index ?? 0, (m.index ?? 0) + m[0].length, m[0]);
  }
  for (const [, f] of forms) {
    if (f.size < 2)
      continue;
    const ranked = [...f.entries()].sort((x, y) => y[1].length - x[1].length);
    const [, majority] = ranked[0];
    const preferred = majority[0][2];
    const preferredForm = ranked[0][0];
    for (const [form, occ] of ranked.slice(1))
      for (const [s, e, w] of occ) {
        if (form === "closed")
          continue;
        const nextWordM = /^\s+([A-Za-z]+)/.exec(text.slice(e, e + 25));
        const nextIsWord = !!nextWordM && !/^(at|in|on|of|for|to|and|or|with|by|from|is|are|was|were|be|as|than|that|which)$/i.test(nextWordM[1]);
        if (form === "hyphen" && preferredForm === "open" && nextIsWord)
          continue;
        if (form === "open" && preferredForm === "hyphen" && !nextIsWord)
          continue;
        const sug = w[0] === w[0].toLowerCase() ? preferred.toLowerCase() : preferred;
        out.push(finding(text, s, e, sug, "consistency.variant", { problem: w, suggestion: sug }));
      }
  }
  return out;
}
function headingRanges(text) {
  const out = [];
  let pos = 0;
  for (const para of text.split("\n\n")) {
    const t = para.trim();
    if (t && !/[.!?:"'”]$/.test(t) && t.split(/\s+/).length <= 15)
      out.push([pos, pos + para.length]);
    pos += para.length + 2;
  }
  return out;
}
function capitalisationRule(text) {
  const out = [];
  const headings = headingRanges(text);
  const occ = /* @__PURE__ */ new Map();
  for (const m of text.matchAll(/(?<![.!?:]\s|^|\n)\b([A-Za-z][a-z]{3,})\b/g)) {
    const w = m[1], s = m.index ?? 0;
    if (headings.some(([a, b]) => s >= a && s < b))
      continue;
    const before = text.slice(Math.max(0, s - 3), s);
    if (/[.!?:"“•▪●◦\-–—]\s*$/.test(before) || s === 0)
      continue;
    if (/[.!?][\d,–-]{0,8}\s+$/.test(text.slice(Math.max(0, s - 12), s)))
      continue;
    const back = text.slice(Math.max(0, s - 40), s);
    const pm = /([A-Za-z]+)[^A-Za-z]{1,3}$/.exec(back);
    const prevWord = pm && !/(^|[.!?:"“]\s*|\n)$/.test(back.slice(0, pm.index)) ? pm[1] : "";
    const nextWord = /^[^A-Za-z]{1,3}([A-Za-z]+)/.exec(text.slice(s + w.length, s + w.length + 30))?.[1] ?? "";
    const capWord = (x) => /^[A-Z]/.test(x);
    if (/^\s*\d/.test(text.slice(s + w.length, s + w.length + 4)))
      continue;
    if (w[0] === w[0].toUpperCase() && /\)\s*$/.test(back))
      continue;
    if (w[0] === w[0].toUpperCase() && (capWord(prevWord) || capWord(nextWord)))
      continue;
    const nextContent = /^(?:[^A-Za-z]{1,3}(?:and|of|for|in|the|a|an|to|with|on|or|vs))*[^A-Za-z]{1,3}([A-Za-z]+)/.exec(text.slice(s + w.length, s + w.length + 40))?.[1] ?? "";
    if (w[0] === w[0].toUpperCase() && capWord(nextContent))
      continue;
    const prevContent = /([A-Za-z]+)(?:[^A-Za-z]{1,3}(?:and|of|for|in|the|a|an|to|with|on|or|vs))+[^A-Za-z]{1,3}$/.exec(back)?.[1] ?? "";
    if (w[0] === w[0].toUpperCase() && capWord(prevContent))
      continue;
    if (w[0] === w[0].toUpperCase()) {
      const around = (text.slice(Math.max(0, s - 45), s) + " " + text.slice(s + w.length, s + w.length + 45)).split(/\s+/).filter((x) => /^[A-Za-z]/.test(x) && !/^(and|of|for|in|the|a|an|to|with|on|or|vs)$/i.test(x));
      if (around.filter((x) => /^[A-Z]/.test(x)).length >= 3)
        continue;
    }
    const k = w.toLowerCase();
    if (!occ.has(k))
      occ.set(k, { cap: [], low: [] });
    (w[0] === w[0].toUpperCase() ? occ.get(k).cap : occ.get(k).low).push([s, s + w.length, w]);
  }
  for (const [, { cap, low }] of occ) {
    if (!cap.length || !low.length)
      continue;
    const minority = cap.length < low.length ? cap : low;
    const majority = cap.length < low.length ? low : cap;
    if (minority.length * 3 > majority.length)
      continue;
    if (minority === low)
      continue;
    for (const [s, e, w] of minority)
      out.push(finding(text, s, e, majority[0][2], "consistency.capitalisation", { problem: w, suggestion: majority[0][2] }));
  }
  return out;
}
function consistencyRules(text, dialect) {
  return [...dialectRule(text, dialect), ...variantRule(text), ...capitalisationRule(text)];
}

// ../../packages/core/dist/rules/mechanics.js
var ABBREV = /* @__PURE__ */ new Set([
  "e.g",
  "i.e",
  "etc",
  "vs",
  "cf",
  "al",
  "approx",
  "ca",
  "fig",
  "figs",
  "no",
  "nos",
  "vol",
  "pp",
  "p",
  "ch",
  "sec",
  "eq",
  "ref",
  "mr",
  "mrs",
  "ms",
  "dr",
  "prof",
  "st",
  "jr",
  "sr",
  "inc",
  "ltd",
  "co",
  "dept",
  "univ",
  "min",
  "max",
  "mg",
  "ml",
  "kg",
  "cm",
  "mm"
]);
function lowercaseSentenceStart(text) {
  const out = [];
  for (const m of text.matchAll(/([A-Za-z.]+)?([.!?]+)(["'”)]?)(\s+)([a-z][a-z']*)/g)) {
    const prevWord = (m[1] ?? "").replace(/\.$/, "").toLowerCase();
    if (m[2] === "." && (ABBREV.has(prevWord) || /^[a-z]$/i.test(prevWord) || /\.[a-z]$/i.test(prevWord)))
      continue;
    const word = m[5];
    const s = (m.index ?? 0) + m[0].length - word.length;
    const fixed = word.charAt(0).toUpperCase() + word.slice(1);
    out.push({
      start: s,
      end: s + word.length,
      problem: word,
      suggestions: [fixed],
      code: "rule.sentenceCapital",
      params: { problem: word, suggestion: fixed },
      source: "rule",
      mqm: "linguistic/capitalization",
      level: 1,
      severity: "minor"
    });
  }
  for (const m of text.matchAll(/(?:^|\n\n)([a-z][a-z']*)/g)) {
    const word = m[1];
    const s = (m.index ?? 0) + m[0].length - word.length;
    const fixed = word.charAt(0).toUpperCase() + word.slice(1);
    out.push({
      start: s,
      end: s + word.length,
      problem: word,
      suggestions: [fixed],
      code: "rule.sentenceCapital",
      params: { problem: word, suggestion: fixed },
      source: "rule",
      mqm: "linguistic/capitalization",
      level: 1,
      severity: "minor"
    });
  }
  return out;
}
var COMPARATIVE = /\b(more|less|fewer|rather|other|better|worse|greater|larger|smaller|higher|lower|longer|shorter|faster|slower|easier|harder|earlier|later)\b/i;
function thenThan(text) {
  const out = [];
  for (const m of text.matchAll(/\bthen\b/gi)) {
    const at = m.index ?? 0;
    const before = text.slice(Math.max(0, at - 60), at).split(/[.;:!?,\n]/).pop() ?? "";
    const words = before.trim().split(/\s+/).filter(Boolean).slice(-4);
    if (!words.some((w) => COMPARATIVE.test(w)))
      continue;
    if (/^(and|but|or|if|since|until|when)$/i.test(words[words.length - 1] ?? ""))
      continue;
    const fixed = m[0][0] === "T" ? "Than" : "than";
    out.push({
      start: at,
      end: at + 4,
      problem: m[0],
      suggestions: [fixed],
      code: "harper.miscellaneous",
      params: { problem: m[0], suggestion: fixed },
      source: "rule",
      mqm: "linguistic/grammar",
      level: 2,
      severity: "major"
    });
  }
  return out;
}
var OWNED = /* @__PURE__ */ new Set([
  "time",
  "attention",
  "needs",
  "safety",
  "health",
  "life",
  "name",
  "rights",
  "privacy",
  "comfort",
  "experience",
  "perspective",
  "decision",
  "consent",
  "condition",
  "family",
  "responsibility",
  "trust",
  "view",
  "role",
  "performance",
  "progress",
  "skills",
  "ability",
  "confidence",
  "records",
  "feedback",
  "well-being",
  "wellbeing"
]);
function missingApostrophe(text) {
  const out = [];
  for (const m of text.matchAll(/\b(the|a|each|every|this|that)\s+([a-z]+[^s\W]s)\s+([a-z-]+)\b/gi)) {
    const word = m[2], next = m[3].toLowerCase();
    if (!OWNED.has(next) || /(ss|us|is|ics|ous)$/i.test(word))
      continue;
    const s = (m.index ?? 0) + m[0].indexOf(word, m[1].length);
    const fixed = `${word.slice(0, -1)}'s`;
    out.push({
      start: s,
      end: s + word.length,
      problem: word,
      suggestions: [fixed, `${word}'`],
      code: "rule.apostrophe",
      params: { problem: word, suggestion: fixed },
      source: "rule",
      mqm: "linguistic/punctuation",
      level: 1,
      severity: "minor"
    });
  }
  return out;
}
var raw = (s, problem, fixed, code, mqm, level, severity) => ({
  start: s,
  end: s + problem.length,
  problem,
  suggestions: [fixed],
  code,
  params: { problem, suggestion: fixed, rule: "1" },
  source: "rule",
  mqm,
  level,
  severity
});
var caseAs = (src, w) => src[0] === src[0].toUpperCase() ? w[0].toUpperCase() + w.slice(1) : w;
function titleCase(text) {
  const out = [];
  for (const m of text.matchAll(/(?<![A-Za-z.])(dr|mr|mrs|ms|prof)\.(?=\s+[A-Z])/g)) {
    const w = m[1], fixed = w[0].toUpperCase() + w.slice(1);
    out.push(raw(m.index ?? 0, w, fixed, "harper.capitalization", "linguistic/capitalization", 1, "minor"));
  }
  return out;
}
function spaceBeforePunct(text) {
  const out = [];
  for (const m of text.matchAll(/([A-Za-z0-9)\]])( +)([:;?!])(?=\s|$)/g)) {
    const s = (m.index ?? 0) + m[1].length;
    out.push(raw(s, m[2] + m[3], m[3], "harper.formatting", "linguistic/punctuation", 1, "minor"));
  }
  return out;
}
function articleAnother(text) {
  const out = [];
  for (const m of text.matchAll(/\b(an?|the)\s+(another)\b/gi)) {
    out.push(raw(m.index ?? 0, m[0], caseAs(m[0], m[2]), "gector.article", "linguistic/grammar", 2, "minor"));
  }
  return out;
}
var POSSESSED = /^(own|[a-z]+(ment|tion|sion|ness|ity|ance|ence|ship|hood|ure|age)s?)$/;
var NOT_NOUN = /^(going|being|not|also|still|all|both|just|only|really|very|so|too|more|most|less|here|there|now|ready|able|sure|likely|aware|due|safe)$/;
function possessiveConfusion(text) {
  const out = [];
  const fix = { "they're": "their", "it's": "its", "you're": "your" };
  for (const m of text.matchAll(/\b(they're|it's|you're|they’re|it’s|you’re)\s+([a-z]+)\b/gi)) {
    const w = m[1].toLowerCase().replace("\u2019", "'"), next = m[2].toLowerCase();
    if (NOT_NOUN.test(next) || !POSSESSED.test(next) || /ing$/.test(next))
      continue;
    out.push(raw(m.index ?? 0, m[1], caseAs(m[1], fix[w]), "harper.spelling", "linguistic/spelling", 1, "major"));
  }
  return out;
}
var PERSON = /^(person|people|man|woman|men|women|someone|anyone|everyone|somebody|anybody|patient|patients|student|students|doctor|doctors|nurse|nurses|teacher|teachers|staff|member|members|user|users|child|children|colleague|colleagues|participant|participants|employee|employees|manager|managers|author|authors|reader|readers|reviewer|reviewers)$/i;
function whichForPerson(text) {
  const out = [];
  for (const m of text.matchAll(/\b([A-Za-z]+)\s+(which)\s+(will|would|can|could|should|must|is|are|was|were|has|have|had|[a-z]+s)\b/g)) {
    if (!PERSON.test(m[1]))
      continue;
    const s = (m.index ?? 0) + m[0].indexOf(m[2], m[1].length);
    out.push(raw(s, m[2], "who", "gector.replace", "linguistic/grammar", 2, "major"));
  }
  return out;
}
var SUBJ_VERB = /^(am|is|are|was|were|have|has|had|do|does|did|will|would|can|could|should|shall|must|may|might|went|go|repeat|agree|think|believe|know|need|want|work|plan|decided|said|met|wrote|made|took)$/i;
function objectPronounSubject(text) {
  const out = [];
  for (const m of text.matchAll(/\b(and)\s+(me)\s+([a-z]+)\b/gi)) {
    if (!SUBJ_VERB.test(m[3]))
      continue;
    const s = (m.index ?? 0) + m[0].indexOf(m[2], m[1].length);
    out.push(raw(s, m[2], "I", "gector.replace", "linguistic/grammar", 2, "major"));
  }
  return out;
}
var PLURAL_HEADS = /* @__PURE__ */ new Set([
  "rich",
  "poor",
  "young",
  "old",
  "elderly",
  "injured",
  "sick",
  "wounded",
  "dead",
  "living",
  "unemployed",
  "homeless",
  "disabled",
  "following",
  "former",
  "latter",
  "majority",
  "minority",
  "remainder",
  "rest",
  "police",
  "staff",
  "team",
  "family",
  "committee",
  "government",
  "public",
  "crew",
  "faculty",
  "couple",
  "pair",
  "data",
  "media",
  "criteria",
  "phenomena",
  "people",
  "children",
  "men",
  "women",
  "cattle",
  "feet",
  "teeth",
  "mice",
  "bacteria",
  "personnel",
  "clergy",
  "both",
  "few",
  "many",
  "several",
  "other",
  "others",
  "same",
  "board",
  "audience",
  "class",
  "group",
  "jury",
  "band",
  "army",
  "number",
  "variety",
  "range",
  "series",
  "species",
  "means",
  "news",
  "research"
]);
var PREP = "of|on|in|at|for|with|from|to|behind|under|inside|near|above|below|between";
var DET = "the|a|an|this|that|its|their|his|her|our|your|each|every|these|those|my";
var SING = { are: "is", were: "was", have: "has" };
var singularHead = (w) => w.length >= 3 && !PLURAL_HEADS.has(w.toLowerCase()) && (!/s$/i.test(w) || /(ss|us|is|sis)$/i.test(w));
function singularSubjectAgreement(text) {
  const out = [];
  const clause = `(?:^|[.!?]\\s+|,\\s+(?:but|and|because|while|although|whereas|so)\\s+|\\b(?:but|because|while|although|whereas|since|when|if)\\s+)`;
  const withDet = new RegExp(`${clause}(The|This|That|Each|Every|A|An|the|this|that|each|every|a|an)\\s+([a-z]+)((?:\\s+(?:${PREP})\\s+(?:(?:${DET})\\s+)?[a-z]+)?)\\s+(are|were|have)\\b`, "gm");
  for (const m of text.matchAll(withDet)) {
    if (!singularHead(m[2]))
      continue;
    const pp = m[3].trim().split(/\s+/);
    if (pp.length && /^(and|or)$/.test(pp[pp.length - 1]))
      continue;
    const verb = m[4], s = (m.index ?? 0) + m[0].length - verb.length;
    out.push(raw(s, verb, SING[verb], "harper.agreement", "linguistic/agreement", 2, "major"));
  }
  const bare = /(?:^|[.!?]\s+)([A-Z][a-z]+(?:ment|tion|sion|ness|ity|ance|ence|ism))\s+(are|were|have)\b/gm;
  for (const m of text.matchAll(bare)) {
    const verb = m[2], s = (m.index ?? 0) + m[0].length - verb.length;
    out.push(raw(s, verb, SING[verb], "harper.agreement", "linguistic/agreement", 2, "major"));
  }
  return out;
}
var rawRule = (start, end, problem, suggestion, code, mqm, extra = {}) => ({
  start,
  end,
  problem,
  suggestions: [suggestion],
  code,
  params: { problem, suggestion, rule: "1", ...extra },
  source: "rule",
  mqm,
  level: 1,
  severity: "minor"
});
function doubledWord(text) {
  const out = [];
  for (const m of text.matchAll(/\b([A-Za-z]+)\s+\1\b/g)) {
    const w = m[1];
    if (/^(had|that|bye|very|so|no|yes|now|well|ha|tut|pooh)$/i.test(w))
      continue;
    if (/^is$/i.test(w) && /\bwhat\b[^.;]{0,40}$/i.test(text.slice(Math.max(0, (m.index ?? 0) - 45), m.index)))
      continue;
    if (w.length >= 5 && /[A-Z][a-z]+\s*$/.test(text.slice(Math.max(0, (m.index ?? 0) - 20), m.index)))
      continue;
    if (/^[A-Z]/.test(w) && w !== w.toLowerCase() && m[0].split(/\s+/)[1][0] === m[0][0] && /^[A-Z][a-z]+$/.test(w) && false)
      continue;
    const s = m.index ?? 0;
    out.push(rawRule(s, s + m[0].length, m[0], w, "harper.repetition", "linguistic/grammar"));
  }
  return out;
}
function itsForItIs(text) {
  const out = [];
  const NOT = /^(not|been|being|a|an|the|very|so|too|also|just|now|still|really|quite|always|never|only|all|time|going|possible|important|clear|likely|unlikely|easy|hard|difficult|necessary|true|false|said|thought|hoped|expected|known|believed|worth|about|because|what|how|why|when|where|that|this|there|here|in|on|at|to|of|for|by|with|as|like|up|out|over|no|one|my|our|your|his|her|their|good|bad|great|better|best|worse|enough|more|less|most|almost|nearly|probably|certainly)$/i;
  for (const m of text.matchAll(/\b([Ii]t['’]s)\s+([a-z]+)\s+([a-z]+)\b/g)) {
    const [, its, w1, w2] = m;
    if (NOT.test(w1) || /(ly|ing|ed)$/.test(w1))
      continue;
    if (/^(to|of|in|on|at|for|by|with|and|or|but|that|than|as|is|are|was|were|be|if|so|because|when|from|about)$/.test(w2))
      continue;
    const s = m.index ?? 0;
    const fix = its[0] === "I" ? "Its" : "its";
    out.push(rawRule(s, s + its.length, its, fix, "harper.agreement", "linguistic/grammar"));
  }
  return out;
}
function repeatedAcrossComma(text) {
  const out = [];
  for (const m of text.matchAll(/\b([A-Za-z]{2,}), \1\b/gi)) {
    if (!/^(the|and|of|to|in|on|for|with|that|this|is|was|are|were|an|or|by|as|at|from|which)$/i.test(m[1]))
      continue;
    if (/^[A-Z]/.test(m[1]))
      continue;
    const s = m.index ?? 0;
    if (/\b(?:very|mildly|moderately|extremely|less|more|most|least|slightly|highly|not)\s+$/i.test(text.slice(Math.max(0, s - 14), s)))
      continue;
    out.push(rawRule(s, s + m[0].length, m[0], m[1], "harper.repetition", "linguistic/grammar"));
  }
  return out;
}
function knownSlips(text) {
  const out = [];
  const pairs = [
    [/\b(a|is a|was a) touch (job|task|time|decision)\b/gi, (m) => m[0].replace(/touch/i, "tough")],
    [/\b([A-Za-z]+)-enable (computing|technolog\w*|systems?|tools?|devices?|applications?|solutions?)\b/g, (m) => m[0].replace("-enable ", "-enabled ")],
    [/\b([A-Za-z]+)-bases\b/g, (m) => m[0].replace(/-bases$/, "-based")],
    [/\bwill (only |also |soon )?because\b/gi, (m) => m[0].replace(/because$/i, "become")],
    [/\b([A-Z])- ray\b/g, (m) => `${m[1]}-ray`],
    [/\b(gross domestic) products\b/gi, (m) => `${m[1]} product`],
    // irregular verbs given a regular ending
    [
      /\b(splitted|teached|catched|buyed|thinked|bringed|choosed|spreaded|setted|putted|cutted|hitted)\b/gi,
      (m) => ({
        splitted: "split",
        teached: "taught",
        catched: "caught",
        buyed: "bought",
        thinked: "thought",
        bringed: "brought",
        choosed: "chose",
        spreaded: "spread",
        setted: "set",
        putted: "put",
        cutted: "cut",
        hitted: "hit"
      })[m[0].toLowerCase()]
    ]
  ];
  for (const [re, fix] of pairs)
    for (const m of text.matchAll(re)) {
      const s = m.index ?? 0;
      out.push(rawRule(s, s + m[0].length, m[0], fix(m), "gector.replace", "linguistic/grammar"));
    }
  for (const m of text.matchAll(/\bin order (avoid|prevent|achieve|obtain|reduce|minimi[sz]e|ensure|allow|facilitate|improve|identify|assess|evaluate|determine|maintain|provide|create|establish|perform|confirm|decrease|increase|limit|protect|preserve|expose|reach|keep|make|get|find|avoiding)\b/gi)) {
    const s = m.index ?? 0;
    out.push(rawRule(s, s + m[0].length, m[0], m[0].replace(/ order /i, (o) => `${o}to `), "gector.replace", "linguistic/grammar"));
  }
  for (const [re, fix, mqm] of [[/\bvas deferent\b/gi, "vas deferens", "linguistic/spelling"], [/\bfoley(?= (catheter|balloon))/g, "Foley", "linguistic/capitalization"]]) {
    for (const m of text.matchAll(re)) {
      const s = m.index ?? 0;
      out.push(rawRule(s, s + m[0].length, m[0], m[0][0] === "V" ? "Vas deferens" : fix, "gector.replace", mqm));
    }
  }
  for (const m of text.matchAll(/\b([IVX]{1,4}|\d{1,2})\.([A-Z]{2,})/g)) {
    const s = m.index ?? 0;
    out.push(rawRule(s, s + m[0].length, m[0], `${m[1]}. ${m[2]}`, "harper.formatting", "linguistic/punctuation"));
  }
  return out;
}
function mechanicsRules(text) {
  return [
    ...lowercaseSentenceStart(text),
    ...thenThan(text),
    ...missingApostrophe(text),
    ...spaceBeforePunct(text),
    ...articleAnother(text),
    ...possessiveConfusion(text),
    ...whichForPerson(text),
    ...objectPronounSubject(text),
    ...singularSubjectAgreement(text),
    ...titleCase(text),
    ...repeatedAcrossComma(text),
    ...doubledWord(text),
    ...itsForItIs(text),
    ...knownSlips(text),
    ...headingNumberDot(text),
    ...twoGroupSuperlative(text)
  ];
}
function headingNumberDot(text) {
  const out = [];
  for (const m of text.matchAll(/(?:(?:^|\n)[ \t]*(\d{1,2}(?:\.\d{1,2})*)|(?<=\s)(\d{1,2}(?:\.\d{1,2})+))([ \t]+\.)(?=[A-Z])/g)) {
    const num = m[1] ?? m[2], gap = m[3];
    const s = (m.index ?? 0) + m[0].length - gap.length;
    out.push({
      start: s,
      end: s + gap.length,
      problem: gap,
      suggestions: [" "],
      code: "rule.headingDot",
      // a layout note, not an error: Word's automatic numbering ("3.1.") in a paragraph set right to left shows its
      // full stop on the other side; the reviewer adds it to the report if wanted (optIn)
      params: { problem: `${num}${gap}`, suggestion: `${num} `, optIn: "1" },
      source: "rule",
      mqm: "linguistic/punctuation",
      level: 1,
      severity: "neutral"
    });
  }
  return out;
}
var COMPARATIVE_OF = {
  highest: "higher",
  lowest: "lower",
  largest: "larger",
  smallest: "smaller",
  longest: "longer",
  shortest: "shorter",
  greatest: "greater",
  best: "better",
  worst: "worse",
  fastest: "faster",
  slowest: "slower"
};
function twoGroupSuperlative(text) {
  if (!/\b(?:two groups|both groups|the two (?:groups|techniques|methods|arms)|two-group|between the two)\b/i.test(text))
    return [];
  if (/\b(?:three|four|five|six|several|multiple) (?:groups|arms|techniques|methods)\b/i.test(text))
    return [];
  const out = [];
  for (const m of text.matchAll(/[^\n]+?(?:[.!?](?=\s+[A-Z(\[]|\s*$)|(?=\n)|$)/g)) {
    const sent = m[0];
    if (!/\bgroups?\b/i.test(sent) || !/\b(?:compared with|compared to|versus|vs\.?|than)\b/i.test(sent))
      continue;
    const sup = /\bthe (highest|lowest|largest|smallest|longest|shortest|greatest|best|worst|fastest|slowest)\b/i.exec(sent);
    if (!sup)
      continue;
    const word = sup[1], fix = COMPARATIVE_OF[word.toLowerCase()];
    const s = (m.index ?? 0) + sup.index;
    const problem = sup[0];
    const suggestion = (problem[0] === "T" ? "A " : "a ") + fix;
    out.push({
      start: s,
      end: s + problem.length,
      problem,
      suggestions: [suggestion],
      code: "rule.twoGroups",
      params: { problem, suggestion },
      source: "rule",
      mqm: "linguistic/word-form",
      level: 2,
      severity: "minor"
    });
  }
  return out;
}

// ../../packages/core/dist/rules/domains.js
var MEDICAL = `
resect resected resection resections pedicle pedicles comparator comparators ethicist ethicists medicolegal medico-legal
generalizability generalisability thromboembolic thromboembolism multicenter multicentre perioperative intraoperative
postoperative preoperative prehabilitation laparotomy cholecystectomy prostatectomy anastomotic dexterity telesurgery
telehealth telemedicine telemonitoring teleconsultation wearable wearables mhealth eHealth biometrics radiomics genomics
proteomics pharmacovigilance comorbidity comorbidities multimorbidity
abdomen abdominal abdominoplasty ablation abscess acetabulum adenocarcinoma adenoma adhesiolysis adnexal
adrenal aetiology etiology aneurysm angiography angioplasty anastomosis anastomoses anastomotic anesthesiologist
anaesthetist antecubital antibiotic antibiotics anticoagulant anticoagulation antiemetic aorta aortic appendectomy
appendicectomy appendicitis arrhythmia arteriovenous arthroscopy arthroscopic ascites atelectasis atraumatic
bariatric biliary biopsy biopsies bipolar bronchoscopy cannula cannulas cannulation carcinoma cardiomyopathy
cardiothoracic catheter catheterization catheterisation caudal cecum caecum cholangiography cholangitis
cholecystectomy cholecystitis choledocholithiasis cholelithiasis cirrhosis colectomy colonoscopy colorectal
comorbidity comorbidities cranial craniotomy cystectomy cystoscopy diathermy diverticulitis diverticulum duodenal
duodenum dysphagia dyspnea dyspnoea echocardiography electrocautery electrosurgery electrosurgical embolism
embolization endarterectomy endometriosis endoscope endoscopic endoscopy endotracheal enterotomy epidural
epigastric esophagectomy oesophagectomy extracorporeal fascia fascial femoral fistula fundoplication fundus
gallbladder gastrectomy gastric gastroenterology gastrointestinal gastroscopy gastrostomy grasper graspers
haemostasis hemostasis haemostatic hemostatic hemicolectomy hepatectomy hepatic hernia herniorrhaphy hernioplasty
hiatal hiatus hydronephrosis hypertension hypotension hysterectomy ileostomy ileum ileus iliac incisional
inguinal insufflation insufflator interventional intracorporeal intraoperative intraoperatively intraperitoneal
intravenous intubation ischemia ischaemia ischemic ischaemic jejunum laparoscope laparoscopes laparoscopic
laparoscopically laparoscopy laparotomy laryngoscopy lithotomy lithotripsy lumbar lymphadenectomy mediastinum
mesentery mesenteric metastasis metastases metastatic minimally morbidity mortality myocardial necrosis nephrectomy
neoplasm neurosurgery neurosurgical nosocomial oncology oncological oophorectomy ophthalmology orthopaedics
orthopedics pancreatectomy pancreatic pancreaticoduodenectomy pancreatitis paracentesis parenchyma pathophysiology
pelvic percutaneous perforation pericardium perioperative peritoneal peritoneum peritonitis pneumoperitoneum
pneumothorax postoperative postoperatively preoperative prostatectomy proximal pyloric pylorus radiography
radiotherapy rectal resection retroperitoneal retroperitoneum robotic sacral sepsis septic seroma sigmoid
sigmoidectomy splenectomy splenic stapler staplers stenosis stent stoma subcostal subcutaneous suprapubic suture
sutured sutures suturing tachycardia thoracic thoracoscopy thoracoscopic thoracotomy thrombosis thyroidectomy
trocar trocars ultrasonography ultrasonic umbilical umbilicus ureter ureteral urethra urology urological
vascular vasculature venous ventral visceral viscera xiphoid
curricula curriculum psychomotor visuospatial haptic haptics proficiency
`;
var DOMAINS = { medical: MEDICAL };
function domainWords(domains = []) {
  return domains.flatMap((d) => (DOMAINS[d] ?? "").split(/\s+/).filter(Boolean)).flatMap((w) => [w, w.charAt(0).toUpperCase() + w.slice(1)]);
}
var AVAILABLE_DOMAINS = Object.keys(DOMAINS);

// ../../packages/core/dist/check.js
var overlaps = (a, b) => a.start < b.end && b.start < a.end;
var ends = (text, i) => /[.!?]/.test(text[i] ?? "") && (i + 1 >= text.length || /\s/.test(text[i + 1]));
function sentenceBounds(text, at) {
  let s = at;
  while (s > 0 && !ends(text, s - 1) && !(text[s - 1] === "\n" && text[s - 2] === "\n"))
    s--;
  while (s < at && /\s/.test(text[s]))
    s++;
  let e = at;
  while (e < text.length && !ends(text, e) && !(text[e] === "\n" && text[e + 1] === "\n"))
    e++;
  while (e < text.length && /[.!?"'”]/.test(text[e]))
    e++;
  return [s, e];
}
function skipZones(text) {
  const z = [];
  const add = (re) => {
    for (const m2 of text.matchAll(re))
      z.push([m2.index ?? 0, (m2.index ?? 0) + m2[0].length]);
  };
  add(/[^\n]*\b(?:Received|Accepted|Revised|Published online|Available online|First published)\b\s*:?[^\n]*\b(?:19|20)\d{2}\b[^\n]*/g);
  add(/(?:^|\n)[ \t]*(?:©|\(c\)|Copyright\b|DOI\b|doi:|https?:\/\/doi)[^\n]*/gi);
  const ref = /(?:^|\n)[ \t]*(?:[IVXLC]+\.?|\d+\.?)?[ \t]*(?:references|bibliography|works cited|literature cited|reference list|cited literature)[ \t]*:?[ \t]*(?=\n|$|\[1\]|1\.\s)/gi;
  let m;
  let last = null;
  while (m = ref.exec(text))
    last = m;
  if (last && (last.index ?? 0) > text.length * 0.3) {
    const from = last.index ?? 0;
    const tail = text.slice(from + last[0].length);
    const app = /\n\n[ \t]*(?:appendix|appendices|supplementary)\b/i.exec(tail);
    z.push([from, app ? from + last[0].length + app.index : text.length]);
  }
  add(/\b(?:https?:\/\/|www\.)[^\s)\]]+(?:(?<=[\/\-.])\s[a-z0-9][^\s)\]]*)*/gi);
  add(/\b(?:doi|DOI|Doi)\s*:?\s*(?:https?:\/\/\S+|10\.\d{4,9}\/\S+)?/g);
  add(/\b10\.\d{4,9}\/[^\s)\]]+/g);
  add(/\b(?:[EeOoPp]-?\s?|Online\s+|Print\s+)?ISSN(?:\s*No\.?)?\s*[:\-]?\s*\d{4}\s*-\s*\d{3}[\dXx]/g);
  add(/\b[\w.+-]+@\s*[\w-]+(?:\s*\.\s*[\w-]+)+\b/g);
  add(/\b[\w.+-]+@(?=\s|$)/g);
  for (const blk of affiliationBlocks(text))
    z.push(blk);
  for (const r of referenceEntries(text))
    z.push(r);
  add(/\b(?:[A-Z] ){3,}[A-Z]\b/g);
  for (const t of text.matchAll(/(?<=^|\n)[ \t]*Table\s+\d+[:.][^\n]*/g)) {
    const from = t.index ?? 0;
    const rest = text.slice(from, from + 8e3);
    const abbr = /\bAbbreviations?:[^\n]*/.exec(rest);
    const end = abbr ? abbr.index + abbr[0].length : rest.indexOf("\n\n", t[0].length) + 1 || rest.length;
    z.push([from, from + end]);
  }
  add(/\b(?:open\s+)?access article (?:distributed )?under the (?:terms of the )?CC[ -]BY[^\n.]{0,40}/gi);
  add(/Copyright\s*©[\s\S]{0,260}?(?:licenses\/[^\s)]*\)?|licen[cs]e\b)/g);
  add(/\b(?:Article History|Publication Issue|Page Number|Received|Revised|Accepted|Published|Keywords?|Corresponding author)\s*:[^\n.]{0,60}/g);
  for (const a of text.slice(0, Math.max(1500, text.length * 0.08)).matchAll(/\b(?:Mr|Mrs|Ms|Miss|Dr|Prof)\.\s[^\n]{0,300}/g))
    z.push([a.index ?? 0, (a.index ?? 0) + a[0].length]);
  return z;
}
var INSTITUTION = /\b(?:University|Universit[éy]|Faculty|Department|Dept\.?|Hospital|College|Institute|School of|Center|Centre|Ministry|Republic|Clinic|Laborator(?:y|ies)|Foundation|Medical Center|Health Sciences?)\b/;
var DEGREE = /\b(?:MD|PhD|MSc|MBBS|MBChB|BSc|MPH|MS|RN|DDS|DMD|PharmD|FRCS|FACS|MRCP|Prof\.?|Dr\.?)\b/;
function affiliationBlocks(text) {
  const out = [];
  for (const m2 of text.matchAll(/\([^()]{8,400}\)/g))
    if (INSTITUTION.test(m2[0]))
      out.push([m2.index ?? 0, (m2.index ?? 0) + m2[0].length]);
  const re = /[^;\n]+/g;
  let m;
  while (m = re.exec(text)) {
    const piece = m[0];
    if (!INSTITUTION.test(piece) && !DEGREE.test(piece))
      continue;
    const words = piece.match(/[A-Za-z][A-Za-z'’.-]*/g) ?? [];
    if (words.length < 2)
      continue;
    const small = words.filter((w) => /^[a-z]/.test(w) && !/^(?:of|and|the|for|de|la|di|von|van|al|el|bin|ibn|at|in|&)$/.test(w)).length;
    if (small / words.length <= 0.15)
      out.push([m.index, m.index + piece.length]);
  }
  return out;
}
function referenceEntries(text) {
  const out = [];
  const AUTHORS = String.raw`(?:[A-Z][A-Za-z'’\-]+(?: [A-Z][A-Za-z'’\-]+)? [A-Z]{1,3}(?:,| et al\.|\.))`;
  const start = new RegExp(String.raw`(?:^|\n)[ \t]*(?:\[?\d{1,3}[.\]][ \t]+)?${AUTHORS}(?:[ \t\n]*${AUTHORS}){1,}`, "g");
  const CITE = /\b(?:19|20)\d{2}\s*[;:]\s*\d*\s*(?:\(\s*[\dS-]+\s*\))?\s*:\s*[A-Za-z]{0,2}\d+|\bet al\.|\bdoi\b|\bpp?\.\s*\d/i;
  for (const m of text.matchAll(start)) {
    const from = (m.index ?? 0) + (m[0].startsWith("\n") ? 1 : 0);
    const rest = text.slice(from, from + 1500);
    const next = /\n[ \t]*(?:\[?\d{1,3}[.\]][ \t]+[A-Z]|\n)/.exec(rest.slice(5));
    const end = next ? next.index + 5 : rest.length;
    if (CITE.test(rest.slice(0, end)))
      out.push([from, from + end]);
  }
  for (const m of text.matchAll(/[^\n.]{0,80}\b(?:19|20)\d{2}\s*;\s*\d*\s*(?:\(\s*[\dS-]+\s*\))?\s*:\s*\n?\s*[A-Za-z]{0,2}\d+(?:\s*[-–]\s*\d+)?\.?/g))
    out.push([m.index ?? 0, (m.index ?? 0) + m[0].length]);
  return out;
}
var NAME_LIKE = /^(?:[A-Z][a-z]*(?:[A-Z][a-z]*)*['’]?s?|[A-Z]{2,10}s?|(?:[A-Za-z]\.)+|[A-Za-z])$/;
function nameLike(word) {
  const w = word.replace(/[.,;:]+$/, (x) => x.startsWith(".") ? "." : "");
  return /\d/.test(w) || NAME_LIKE.test(w) || /^doi$/i.test(w);
}
function britishOf(word, suggestion) {
  if (!suggestion)
    return false;
  const w = word.toLowerCase(), s = suggestion.toLowerCase();
  const forms = [
    w.replace(/our/g, "or"),
    w.replace(/ll(ed|ing|er|ers)$/, "l$1"),
    w.replace(/tre(s|d)?$/, "ter$1"),
    w.replace(/gement/, "gment"),
    w.replace(/ae/g, "e"),
    w.replace(/oe/g, "e"),
    w.replace(/ogue$/, "og"),
    w.replace(/ence$/, "ense"),
    w.replace(/is(e|es|ed|ing|ation|ations)$/, "iz$1").replace(/ys(e|es|ed|ing)$/, "yz$1")
  ];
  return forms.some((x) => x === s && x !== w);
}
function ukUsPair(a, b) {
  if (!b)
    return false;
  const x = a.toLowerCase(), y = b.toLowerCase();
  return x.length === y.length && [...x].every((c, i) => c === y[i] || c === "s" && y[i] === "z" || c === "z" && y[i] === "s");
}
function frontMatter(doc) {
  const { title } = articleHeader(doc);
  if (!title)
    return null;
  const head = doc.text.slice(0, 6e3);
  const t = head.replace(/\s+/g, " ").indexOf(title) >= 0 ? head.search(new RegExp(title.split(/\s+/).slice(-2).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("\\s+"))) : -1;
  const abs = /(?:^|\n)[ \t]*(?:abstract|summary)[ \t]*(?::|\.|\n|$|\s(?=[A-Z]))/i.exec(head);
  if (t < 0 || !abs || abs.index <= t)
    return null;
  const from = t + title.split(/\s+/).slice(-2).join(" ").length;
  const between = head.slice(from, abs.index);
  if (abs.index - from > 2500 || (between.match(/[a-z]{3,}\. [A-Z]/g)?.length ?? 0) > 2)
    return null;
  return [from, abs.index];
}
function citationPlacement(full) {
  const refAt = full.search(/\n[ \t]*(?:references|bibliography)\b/i);
  const text = refAt > full.length * 0.3 ? full.slice(0, refAt) : full;
  const CITE = String.raw`(?:\[\s*\d{1,3}(?:\s*[,–-]\s*\d{1,3})*\s*\]|\]\s*\d{1,3}(?:\s*[,–-]\s*\d{1,3})*\s*\[)`;
  const ABBR = /(?:^|[^A-Za-z])(?:al|etc|e\.g|i\.e|n\.s|vs|cf|Fig|Figs|fig|figs|No|Nos|Ref|Refs|ref|refs|Eq|Eqs|Suppl|ed|eds|Vol|vol|p|pp)$/;
  const after = [...text.matchAll(new RegExp(String.raw`[A-Za-z)]\s?(\.)\s*${CITE}`, "g"))].filter((m) => !ABBR.test(text.slice(Math.max(0, (m.index ?? 0) - 12), (m.index ?? 0) + 1)));
  const before = [...text.matchAll(new RegExp(String.raw`[A-Za-z)]\s*${CITE}\s*(\.)`, "g"))];
  const minority = after.length >= 3 && before.length >= 1 && after.length >= 2 * before.length ? { list: before, style: "after" } : before.length >= 3 && after.length >= 1 && before.length >= 2 * after.length ? { list: after, style: "before" } : null;
  if (!minority)
    return [];
  const first = (minority.style === "after" ? after : before)[0];
  const tidy = (x) => x.replace(/\s+/g, " ").trim().replace(/\]([\d,\s–-]+)\[/g, (_, n) => `[${n.trim()}]`);
  const example = tidy(text.slice(text.slice(0, first.index ?? 0).search(/\S*$/), (first.index ?? 0) + first[0].length));
  const citeOf = (x) => tidy((x.match(new RegExp(CITE)) ?? [""])[0]);
  const spaced = minority.style === "after" ? /\.\s+[[\]]/.test(first[0]) : /[A-Za-z)]\s+[[\]]/.test(first[0]);
  return minority.list.map((m) => {
    const at = (m.index ?? 0) + 1;
    const end = (m.index ?? 0) + m[0].length;
    const cite = citeOf(m[0]);
    const fix = minority.style === "after" ? `.${spaced ? " " : ""}${cite}` : `${spaced ? " " : ""}${cite}.`;
    const from = text.slice(0, m.index ?? 0).search(/\S*$/);
    const word = text.slice(from, at);
    const shown = tidy(text.slice(from, end));
    return {
      start: at,
      end,
      problem: text.slice(at, end),
      suggestions: [fix],
      code: `rule.citation.${minority.style}`,
      params: { problem: shown, example, fix: word + fix },
      source: "consistency",
      mqm: "style/inconsistent",
      level: 2,
      severity: "minor"
    };
  });
}
function startsPrintedLine(doc, at) {
  let k = at - 1;
  while (k >= 0 && /\s/.test(doc.text[k]))
    k--;
  if (k < 0)
    return true;
  return doc.lines[2 * k] !== doc.lines[2 * at] || doc.lines[2 * k + 1] !== doc.lines[2 * at + 1];
}
function midSentence(text, at) {
  const before = text.slice(Math.max(0, at - 4), at);
  return !/(^|[.!?:"“\n]\s*)$/.test(before) && at > 0;
}
function tidyGector(text, x) {
  if (x.code !== "gector.appendPunct")
    return;
  const add = x.params?.add ?? "";
  if (add === "-") {
    const next = /^\s+([A-Za-z]+)/.exec(text.slice(x.end, x.end + 30));
    if (!next)
      return;
    x.end += next[0].length;
    x.problem = text.slice(x.start, x.end);
    x.suggestions = [`${text.slice(x.start, x.end - next[0].length)}-${next[1]}`];
  } else if (add) {
    x.suggestions = [`${x.problem}${add}`];
    if (add === ",")
      x.severity = "neutral";
  }
  x.params = { ...x.params, problem: x.problem, suggestion: x.suggestions[0] ?? "" };
}
var LATIN_EPITHET = /(ensis|ia|ii|ae|us|um|is|i|a|es|oides)$/;
var AUX = /^(was|were|is|are|be|been|has|have|had)$/i;
var FUNCTION = /^(at|in|on|of|for|to|and|or|with|by|from|is|are|was|were|be|as|than|that|which|the|a|an)$/i;
function editDistance(a, b) {
  a = a.toLowerCase();
  b = b.toLowerCase();
  const d = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let prev = d[0];
    d[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const t = d[j];
      d[j] = Math.min(d[j] + 1, d[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = t;
    }
  }
  return d[b.length];
}
function falseAlarm(text, f, engineKnows) {
  const before = text.slice(Math.max(0, f.start - 60), f.start);
  const after = text.slice(f.end, f.end + 30);
  const sug = f.suggestions[0];
  const prevWord = /([A-Za-z]+)\W*$/.exec(before)?.[1] ?? "";
  if (/^(was|is|has)$/i.test(f.problem) && /^(were|are|have)$/i.test(sug ?? "") && /\b(most|much|all|some|part|half|majority|rest|remainder|none)\s+of\s+(the|this|that|our|their|its)\s+(sample|group|cohort|population|study|team|staff|class|panel|series|population|total)\s*$/i.test(before))
    return true;
  if (/^\s*bytes?$/i.test(sug ?? ""))
    return true;
  if (f.code === "harper.wordChoice" && sug && sug.toLowerCase() === `${f.problem.toLowerCase()} to`)
    return true;
  if (f.code === "harper.wordChoice" && /^to [a-z]+ed$/i.test(f.problem) && sug && /^to [a-z]+$/i.test(sug) && /^\s+[a-z]/.test(after))
    return true;
  if (f.code === "harper.wordChoice" && /^(non|de|un|in|dis|post|pre|anti|re)[a-z]{4,}$/i.test(f.problem) && sug && /^[a-z]+$/i.test(sug) && sug.slice(-5).toLowerCase() === f.problem.slice(-5).toLowerCase())
    return true;
  if (/^effects?$/i.test(f.problem) && /^affects?$/i.test(sug ?? "") && !/\b(?:to|will|would|can|could|may|might|must|should|not|does|did|do|they|we|it|that|which|who)\s*$/i.test(before))
    return true;
  if (f.code === "gector.missingWord" && sug && new RegExp(`^${f.problem.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")} (?:was|were|is|are)$`, "i").test(sug) && /^\s+[a-z]+ed\s+(?:for|to|from|over|until|into|across|through|beyond|by|in|throughout)\b/.test(after))
    return true;
  if (/^whom$/i.test(f.problem) && /\b(?:of|to|with|for|by|from|among|about|whom)\s*$/i.test(before))
    return true;
  if (f.code === "harper.miscellaneous" && /^[AB]$/.test(f.problem) && midSentence(text, f.start))
    return true;
  if (f.code === "harper.capitalization" && f.problem === "i" && (/^\s*[)=,.;:]/.test(after) || /\b(?:node|provider|item|subject|participant|patient|study|group|class|unit|index|for|each|of)\s*$/i.test(before) || /[Σ∑=(]\s*$/.test(before)))
    return true;
  if (/^(?:is|was|has)$/i.test(f.problem) && /\b[ijkn]\s+$/.test(before) && !/(?:^|[.!?]\s+)[ijkn]\s+$/.test(before))
    return true;
  if (f.code === "harper.capitalization" && /^[a-z]$/.test(f.problem) && /^-[A-Za-z0-9]/.test(after))
    return true;
  if (f.code === "harper.formatting" && /^(?:ie|eg),?$/i.test(f.problem))
    return true;
  if (f.code === "harper.formatting" && f.problem === "-" && /\d$/.test(before) && /^\d/.test(after)) {
    const hy = (text.match(/\d-\d/g) ?? []).length, en = (text.match(/\d–\d/g) ?? []).length;
    if (hy >= 3 * en || /\d{3,}$/.test(before) || /^\d{3,}/.test(after))
      return true;
  }
  if (f.code === "harper.punctuation" && f.problem === "," && /(?:^|\s)[A-Za-z0-9]{1,4}$/.test(before) && /^[A-Za-z0-9]{1,4}(?:\s|[),.;]|$)/.test(after))
    return true;
  if (f.code === "harper.punctuation" && /^in addition$/i.test(f.problem) && /^\s+to\b/i.test(after))
    return true;
  if (f.code === "consistency.capitalisation" && /["“”']\s*$/.test(before))
    return true;
  if (f.source === "gector" && /^(?:in|out)patients?$/i.test(f.problem))
    return true;
  if (f.mqm === "linguistic/spelling" && f.source === "harper" && sug) {
    if (/['’]s$/.test(sug) && !/['’]/.test(f.problem))
      return true;
    if (/^[A-Za-z]+$/.test(f.problem) && /^[A-Za-z]+$/.test(sug) && editDistance(f.problem, sug) >= 3)
      return true;
  }
  if (f.code === "harper.miscellaneous" && /^an?$/i.test(f.problem) && /^\s*[A-Z]{2,}\b/.test(after)) {
    const letter = after.trim()[0];
    const vowelSound = "AEFHILMNORSX".includes(letter);
    if (vowelSound === /^an$/i.test(f.problem))
      return true;
  }
  if (f.code === "harper.miscellaneous" && /^[AB]$/.test(f.problem) && /^\s+[A-Z][a-z]/.test(after) && /[).:]\s*$/.test(before))
    return true;
  if (sug && /\s/.test(sug) && /^[A-Za-z]+$/.test(f.problem) && sug.replace(/\s+/g, "").toLowerCase() === f.problem.toLowerCase())
    return true;
  if (f.code === "harper.capitalization" && /(?:^|\s)\d{1,2}[.)]\s*$/.test(before))
    return true;
  if (f.code === "gector.appendPunct") {
    const lineStart = before.lastIndexOf("\n") + 1;
    const line = (before.slice(lineStart) + f.problem).trim();
    if (/^\s*\n/.test(after) && (line.split(/\s+/).length <= 10 || /^(?:Rule|Step|Table|Fig\.?|Figure|Section|Chapter|Comment|Box)\s*\d*\s*[:.]/i.test(line)))
      return true;
  }
  if (/^to \w+ed$/i.test(f.problem) && /\b(?:equivalent|similar|identical|due|related|compared|according|prior|close|adjacent|attached|referred|exposed|subjected|parallel|lateral|medial|superior|inferior|proximal|distal|anterior|posterior|opposite|next|leading|applied|limited|restricted|confined|secondary|lead)\s*$/i.test(before))
    return true;
  if (f.code === "gector.appendPunct" && /\)$/.test(f.problem))
    return true;
  const first = f.problem.split(/\s+/)[0];
  const prevAt = f.start - before.length + before.lastIndexOf(prevWord);
  if (/^[a-z]{5,}$/.test(first) && /^[A-Z][a-z]{2,}$/.test(prevWord) && LATIN_EPITHET.test(first) && (midSentence(text, prevAt) || !engineKnows?.(prevWord.toLowerCase())) && (f.mqm === "linguistic/spelling" && !engineKnows?.(first) || f.code === "harper.repetition"))
    return true;
  if (f.code === "harper.repetition" && /^(really|very|so|much|far|again|more|many),?\s+\1$/i.test(f.problem))
    return true;
  if (f.code === "harper.formatting" && (f.problem === "..." || /^["“”]$/.test(f.problem)))
    return true;
  if ((f.code === "rule.sentenceCapital" || f.code === "harper.capitalization") && /(\.\.\.|…)\s*["“]?\s*$/.test(before))
    return true;
  if (f.code === "harper.agreement" && /^it['’]s$/i.test(f.problem) && /^\s+(long\s+)?been\b|^\s+(already|just|always|never|not)\s+\w+(ed|en)\b/i.test(after))
    return true;
  if (f.code === "harper.agreement" && /^an?\s+[a-z]+$/i.test(f.problem) && sug && !/^an?\s/i.test(sug))
    return true;
  if (f.source === "gector" && /^were$/i.test(f.problem) && sug === "was" && /\b(if|as if|as though|wish|whether)\s+(he|she|it|i|the \w+)\s*$/i.test(before))
    return true;
  if (f.code === "gector.delete" && AUX.test(f.problem))
    return true;
  if (f.code === "harper.wordChoice" && /^to$/i.test(f.problem) && /\bfrom\b[^.;]{0,40}$/i.test(before))
    return true;
  if (f.code === "harper.capitalization" && /^[A-Z][a-z]+$/.test(f.problem) && sug === f.problem.toUpperCase())
    return true;
  if (f.code === "harper.grammar" && !sug)
    return true;
  void FUNCTION;
  return false;
}
var COMMON_VERB = /^(come|comes|use|go|make|take|give|show|help|need|provide|allow|have|do|see|get|work|play|appear|seem|remain|become|live|die|grow|know|think|say|find|tell|ask|feel|try|leave|call|keep|let|begin|run|move|hold|bring|happen|write|sit|stand|lose|pay|meet|include|continue|set|learn|change|lead|understand|watch|follow|stop|create|speak|read|spend|open|walk|win|offer|remember|love|consider|buy|wait|serve|send|expect|build|stay|fall|cut|reach|kill|raise|pass|sell|decide|return|explain|hope|develop|carry|break|receive|agree|support|hit|produce|eat|cover|catch|draw|choose|cause|point|treat|report|describe|face|prefer|perform|apply|rely|depend|tend|are|were|can|could|will|would|should|may|might|must)$/;
var PRONOUN = /^(it|its|it's|they|them|their|theirs|he|him|his|she|her|hers|this|that|these|those|we|us|our|which|who|whom|whose)$/i;
var PREPOSITION = /^(in|on|at|of|for|to|with|by|from|into|onto|about|over|under|between|among|through|during|within|without|towards?|upon)$/i;
function patternRules(text, lexicon2) {
  if (!lexicon2)
    return [];
  const out = [];
  const known = (w) => w.length >= 3 && lexicon2(w);
  const raw2 = (s, problem, fix) => ({
    start: s,
    end: s + problem.length,
    problem,
    suggestions: [fix],
    code: "gector.verbForm",
    params: { problem, suggestion: fix },
    source: "rule",
    mqm: "linguistic/word-form",
    level: 2,
    severity: "major"
  });
  const base2 = (w) => {
    const tries = /ied$/.test(w) ? [w.slice(0, -3) + "y"] : /ies$/.test(w) ? [w.slice(0, -3) + "y"] : /ed$/.test(w) ? [w.slice(0, -1), w.slice(0, -2), w.slice(0, -3)] : /(sh|ch|ss|x|z|o)es$/.test(w) ? [w.slice(0, -2)] : /s$/.test(w) ? [w.slice(0, -1)] : [];
    return tries.find((t) => t.length >= 4 && known(t) && !/(ed|s)$/.test(t) && !FUNCTION.test(t)) ?? null;
  };
  for (const m of text.matchAll(/\b(can|could|will|would|shall|should|may|might|must|cannot|to)\s+(not\s+)?([a-z]{4,})\b/g)) {
    const w = m[3];
    if (m[1] === "to")
      continue;
    if (!/(ed|s)$/.test(w) || /(ss|us|is|ous)$/.test(w) || /^(always|perhaps|sometimes|also|thus|nevertheless|seems?|less|unless|nonetheless|has|was|does|is)$/.test(w))
      continue;
    const b = base2(w);
    if (!b)
      continue;
    const s = (m.index ?? 0) + m[0].length - w.length;
    out.push(raw2(s, w, b));
  }
  const PLURAL_FIX = { has: "have", is: "are", was: "were", does: "do" };
  for (const m of text.matchAll(/(?:^|[.!?]\s+(?:[A-Z][a-z]+\s+)?|,\s+|\b\d+\s+|\b[A-Z]{2,5}\s+|\b(?:[Tt]he|[Tt]hese|[Tt]hose|[Mm]any|[Mm]ost|[Aa]ll|[Ss]ome|[Oo]ur|[Tt]heir|[Bb]oth|[Ss]everal|[Oo]ther|[Ss]uch)\s+)([A-Za-z]+(?:ians|ists|ents|ants|ors|ees|ives|dies|gies|pies|ties))\s+(has|is|was|does)\b/gm)) {
    const noun = m[1], lower = noun.toLowerCase();
    const singular = /ies$/.test(lower) ? lower.slice(0, -3) + "y" : lower.slice(0, -1);
    if (!known(lower) || !known(singular) || /^(species|series)$/.test(lower))
      continue;
    const lead = text.slice(Math.max(0, (m.index ?? 0) - 60), (m.index ?? 0) + m[0].indexOf(noun)).split(/[,.;:!?]/).pop() ?? "";
    if (lead.trim().split(/\s+/).slice(-4).some((w) => /^(?:of|with|for|to|in|on|from|by|about|among|between|than|like|without|under|over|after|before|during|against|toward|towards|including|amongst)$/i.test(w)))
      continue;
    if (/^[A-Z]/.test(noun) && new RegExp(`[a-z,;]\\s+${noun}\\b`).test(text))
      continue;
    const verb = m[2], s = (m.index ?? 0) + m[0].length - verb.length;
    out.push({
      start: s,
      end: s + verb.length,
      problem: verb,
      suggestions: [PLURAL_FIX[verb]],
      code: "harper.agreement",
      params: { problem: verb, suggestion: PLURAL_FIX[verb] },
      source: "rule",
      mqm: "linguistic/agreement",
      level: 2,
      severity: "major"
    });
  }
  for (const m of text.matchAll(/\b(?:to|of|for|with|on|about|by|from|into|regarding|despite)\s+(it['’]s)\s+(?!been\b|not\b|also\b|just\b)[a-z]/gi)) {
    const s0 = (m.index ?? 0) + m[0].lastIndexOf(m[1]);
    out.push({
      start: s0,
      end: s0 + m[1].length,
      problem: m[1],
      suggestions: ["its"],
      code: "harper.miscellaneous",
      params: { problem: m[1], suggestion: "its" },
      source: "rule",
      mqm: "linguistic/spelling",
      level: 1,
      severity: "major"
    });
  }
  for (const m of text.matchAll(/\b(?:of|after|before|for|with|about|on|from|by|despite|during|regarding)\s+(there)\s+([a-z]+|\d+)/gi)) {
    if (/^(is|are|was|were|be|being|been|will|would|may|might|can|could|should|must|has|have|had|seems?|appears?|exists?|remains?|and|or|in|at|to|for|as|is)$/i.test(m[2]))
      continue;
    const s0 = (m.index ?? 0) + m[0].indexOf(m[1], m[0].length - m[1].length - m[2].length - 2);
    out.push({
      start: s0,
      end: s0 + 5,
      problem: m[1],
      suggestions: [m[1][0] === "T" ? "Their" : "their"],
      code: "harper.miscellaneous",
      params: { problem: m[1], suggestion: "their" },
      source: "rule",
      mqm: "linguistic/spelling",
      level: 1,
      severity: "major"
    });
  }
  for (const m of text.matchAll(/\b(two|three|four|five|six|seven|eight|nine|ten|several|many|few|various)\s+([a-z]{4,})(?=\s*[,.;:)(]|\s+(?:of|in|with|were|that|which|who|from|at|per|for|involved|included|studied|compared)\b)/gi)) {
    const n = m[2];
    if (/s$/.test(n) || /^(research|data|evidence|information|staff|personnel|equipment|software|feedback|advice|knowledge|people|children|women|criteria|sheep|fish|hundred|thousand|million|billion|dozen|percent|times|other|others|more|less|such|each|which|those|these|them|then|than|when|where|were|year|years)$/i.test(n))
      continue;
    const plural = /(s|x|z|ch|sh)$/.test(n) ? n + "es" : /[^aeiou]y$/.test(n) ? n.slice(0, -1) + "ies" : n + "s";
    if (!known(n) || !known(plural) || /(ing|ed|ly|ive|ous|al|ful|less|able|ible|ic|ent|ant)$/.test(n))
      continue;
    const s0 = (m.index ?? 0) + m[0].length - n.length;
    out.push({
      start: s0,
      end: s0 + n.length,
      problem: n,
      suggestions: [plural],
      code: "gector.number",
      params: { problem: n, suggestion: plural },
      source: "rule",
      mqm: "linguistic/word-form",
      level: 2,
      severity: "major"
    });
  }
  for (const m of text.matchAll(/\b([a-z]{3,}[^s\W'])s\s+(that|which|who)\s+([a-z]{3,}[^s\W]s)\s+([a-z]+)/g)) {
    const noun = m[1] + "s", verb = m[3];
    if (COMMON_VERB.test(m[4]))
      continue;
    if (!known(m[1]) || /^(is|has|was|does|means|news|series|species|this|thus|its|plus|focus|always|perhaps|sometimes|also)$/.test(verb))
      continue;
    const b = base2(verb);
    if (!b || !known(b))
      continue;
    const s = (m.index ?? 0) + m[0].indexOf(verb, noun.length + m[2].length + 1);
    out.push(raw2(s, verb, b));
  }
  return out;
}
function fixCase(f) {
  const sug = f.suggestions[0];
  if (sug && /^an?$/i.test(f.problem) && /^an?$/i.test(sug) && f.problem[0] === "A" && sug === sug.toUpperCase() && sug.length > 1) {
    f.suggestions = ["An"];
    f.params = { ...f.params, suggestion: "An" };
  }
}
function gectorDoubtful(text, x) {
  const before = text.slice(Math.max(0, x.start - 160), x.start);
  const sug = x.suggestions[0] ?? "";
  if (x.code === "gector.verbForm" || x.code === "gector.number") {
    if (x.code === "gector.verbForm" && /^\s*,/.test(text.slice(x.end, x.end + 3)))
      return true;
    const nounLike = /\b(several|many|few|various|multiple|these|those|both|two|three|four|five|all|the|a|an)\s*$/i.test(before) || /^\s+(are|is|were|was|have|has)\b/i.test(text.slice(x.end, x.end + 8));
    if (!nounLike && (sug === `${x.problem}s` || sug === `${x.problem}es`)) {
      const clause = before.split(/[.;:!?]/).pop() ?? "";
      if (/\b[a-z]{3,}[^s\W]s\b.*\b(of|in|for|with|on|from|by|across|between)\b/i.test(clause))
        return true;
      if (/\w+,\s+\w+,?\s+and\s+\w+\s*$/.test(clause))
        return true;
    }
  }
  if (x.code === "gector.replace" && PRONOUN.test(x.problem) && PRONOUN.test(sug))
    return true;
  if (x.code === "gector.replace" && /^being$/i.test(x.problem) && /\bto\s*$/.test(before))
    return true;
  return false;
}
var isCapitalStart = (f) => (f.code === "rule.sentenceCapital" || f.code === "harper.capitalization") && /^[a-z]/.test(f.problem) && (f.suggestions[0] ?? "").toLowerCase() === f.problem.toLowerCase();
function frontMatterLineStart(doc, at) {
  const b = doc.boxes[at];
  if (!b)
    return false;
  let k = at - 1;
  while (k > 0 && /\s/.test(doc.text[k]))
    k--;
  const a = doc.boxes[k];
  if (!a)
    return false;
  if ((a.page !== b.page || a.line !== b.line) && !/[.!?:]["”’')\]]*$/.test(doc.text.slice(Math.max(0, k - 3), k + 1)))
    return true;
  if (a.page === b.page && a.line === b.line && b.x0 - a.x1 > 3 * Math.max(1, b.y1 - b.y0))
    return true;
  const prev = (doc.text.slice(Math.max(0, k - 120), k).split(/[.!?]\s/).pop() ?? "").trim();
  if (prev.split(/\s+/).length < 3)
    return false;
  const pages = /* @__PURE__ */ new Set();
  for (let i = doc.text.indexOf(prev); i >= 0 && pages.size < 3; i = doc.text.indexOf(prev, i + 1))
    pages.add(doc.lines[2 * i]);
  return pages.size >= 3;
}
function startsLineAfterStop(doc, at) {
  let k = at - 1;
  while (k > 0 && /\s/.test(doc.text[k]))
    k--;
  const a = doc.boxes[k], b = doc.boxes[at];
  if (!a || !b)
    return false;
  if (a.page !== b.page)
    return false;
  if (a.line === b.line)
    return false;
  const h = Math.max(1, b.y1 - b.y0);
  return a.y0 > b.y0 + 1 || b.y0 - a.y1 > 2.5 * h || a.x1 < b.x0 + h;
}
var pageLines2 = /* @__PURE__ */ new WeakMap();
function linesOf(doc) {
  let m = pageLines2.get(doc);
  if (m)
    return m;
  m = /* @__PURE__ */ new Map();
  const seen = /* @__PURE__ */ new Map();
  for (const b of doc.boxes) {
    if (!b)
      continue;
    const key = `${b.page}:${b.line}`;
    const l = seen.get(key);
    if (!l) {
      const nl = { line: b.line, x0: b.x0, x1: b.x1, y0: b.y0 };
      seen.set(key, nl);
      if (!m.has(b.page))
        m.set(b.page, []);
      m.get(b.page).push(nl);
    } else {
      l.x0 = Math.min(l.x0, b.x0);
      l.x1 = Math.max(l.x1, b.x1);
      l.y0 = Math.min(l.y0, b.y0);
    }
  }
  pageLines2.set(doc, m);
  return m;
}
function printedLine(doc, page, line) {
  const all = linesOf(doc).get(page) ?? [];
  const me = all.find((l) => l.line === line);
  if (!me)
    return { line };
  const overlap = (a, b) => Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > 2;
  const sameColumn = all.filter((l) => overlap(l, me));
  const beside = all.filter((l) => !overlap(l, me) && Math.abs(l.y0 - me.y0) < 400);
  let column;
  if (beside.length >= 3)
    column = beside.some((l) => l.x1 <= me.x0) ? 2 : 1;
  const rows = new Set(sameColumn.filter((l) => l.y0 < me.y0 - 1).map((l) => Math.round(l.y0)));
  return { line: rows.size + 1, column };
}
function properNames(text, lexicon2, live = false) {
  const lower = /* @__PURE__ */ new Set(), capMid = /* @__PURE__ */ new Map(), caps = /* @__PURE__ */ new Set();
  for (const m of text.matchAll(/[A-Za-z][A-Za-z'’]*[A-Za-z]/g)) {
    const w = m[0];
    if (w[0] === w[0].toLowerCase()) {
      lower.add(w.toLowerCase());
      continue;
    }
    if (w === w.toUpperCase())
      continue;
    caps.add(w);
    if (midSentence(text, m.index))
      capMid.set(w, (capMid.get(w) ?? 0) + 1);
  }
  const names = /* @__PURE__ */ new Set();
  for (const m of text.matchAll(/\b(?:(?:patient|full|first|last|family|doctor|physician|referring|consultant|author|student|employee)?\s*name|patient|doctor|physician|surgeon|consultant|referred by|requested by|reported by|reviewed by|dr|mr|mrs|ms|miss|prof|professor|sheikh|eng)\b\.?\s*:?\s*((?:[A-Z][A-Za-z'’-]+\s*){1,4})/gi)) {
    for (const w of m[1].split(/\s+/))
      if (/^[A-Z][A-Za-z'’-]+$/.test(w) && !/^(Age|Sex|Date|Gender|Test|Result|Unit|Dr|Mr|Mrs|Ms|Prof|The|And|Of|Name|Patient|ID|No)$/.test(w))
        names.add(w);
  }
  for (const w of caps) {
    if (lower.has(w.toLowerCase()))
      continue;
    const known = lexicon2 ? lexicon2(w.toLowerCase()) : true;
    if (!known && (!live || (capMid.get(w) ?? 0) >= 1) || (capMid.get(w) ?? 0) >= 2)
      names.add(w);
  }
  return names;
}
function touchesName(f, names) {
  const sug = f.suggestions[0] ?? "";
  for (const m of f.problem.matchAll(/[A-Za-z][A-Za-z'’]*[A-Za-z]/g)) {
    if (!names.has(m[0]))
      continue;
    if (new RegExp(`(^|[^A-Za-z])${m[0].replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}([^A-Za-z]|$)`).test(sug))
      continue;
    return true;
  }
  return false;
}
function locate(doc, start, end) {
  const i = Math.min(Math.max(0, start), doc.text.length - 1);
  const page = doc.lines[2 * i], line = doc.lines[2 * i + 1];
  const byLine = /* @__PURE__ */ new Map();
  for (let k = start; k < Math.max(end, start + 1) && k < doc.boxes.length; k++) {
    const b = doc.boxes[k];
    if (!b)
      continue;
    const key = `${b.page}:${b.line}`;
    const r = byLine.get(key);
    if (!r)
      byLine.set(key, { page: b.page, x0: b.x0, y0: b.y0, x1: b.x1, y1: b.y1 });
    else {
      r.x0 = Math.min(r.x0, b.x0);
      r.y0 = Math.min(r.y0, b.y0);
      r.x1 = Math.max(r.x1, b.x1);
      r.y1 = Math.max(r.y1, b.y1);
    }
  }
  if (!byLine.size) {
    for (const k of [start - 1, end]) {
      const b = doc.boxes[k];
      if (b) {
        byLine.set("n", { page: b.page, x0: b.x0, y0: b.y0, x1: b.x1, y1: b.y1 });
        break;
      }
    }
  }
  const [ss, se] = sentenceBounds(doc.text, start);
  const printed = printedLine(doc, page, line);
  return {
    page,
    line: printed.line,
    column: printed.column,
    rects: [...byLine.values()],
    sentence: doc.text.slice(ss, se).replace(/\s+/g, " "),
    sentenceStart: doc.text.slice(ss, start).replace(/\s+/g, " ").length
  };
}
function devKeep() {
  const v = typeof process !== "undefined" ? process.env?.GP_KEEP : void 0;
  return v ? Number(v) : void 0;
}
function trace(where, all, text) {
  const want = typeof process !== "undefined" ? process.env?.GP_TRACE : void 0;
  if (!want)
    return;
  const at = text.indexOf(want);
  const hit = all.filter((f) => at >= 0 && f.start < at + want.length + 2 && f.end > at - 2).map((f) => `${f.code}[${f.problem}]`);
  console.error(where, hit);
}
function masked(doc) {
  const fm = frontMatter(doc);
  const zones = [...skipZones(doc.text), ...fm ? [fm] : []].map(([a, b]) => {
    while (a > 0 && /\w/.test(doc.text[a - 1]))
      a--;
    while (b < doc.text.length && /\w/.test(doc.text[b]))
      b++;
    return [a, b];
  });
  zones.push(...(doc.sups ?? []).map(([a, b]) => [a, b]));
  const chars = doc.text.split("");
  for (const [a, b] of zones)
    for (let k = a; k < b; k++)
      if (!/\s/.test(chars[k]))
        chars[k] = " ";
  return { zones, text: chars.join("") };
}
var INN_STEM = /(?:mab|cept|tinib|nib|ciclib|lisib|parib|sertib|degib|zomib|vastatin|pril|sartan|olol|dipine|conazole|azole|mycin|micin|cillin|floxacin|cycline|previr|buvir|asvir|vir|glutide|tide|gliptin|gliflozin|parin|xaban|gatran|platin|taxel|rubicin|tecan|dronate|lukast|setron|tidine|prazole|oxetine|triptan|semide|thiazide|caine|curium|barbital|azepam|zolam|trexate|citabine|fovir)$/i;
function spellingDoubtful(doc, text, f, freq, lexicon2, live = false) {
  if (f.mqm !== "linguistic/spelling")
    return false;
  return isDialectVariant(f.problem) || nameLike(f.problem) && !(live && /^[A-Z][a-z]+$/.test(f.problem) && !midSentence(text, f.start)) || ukUsPair(f.problem, f.suggestions[0]) || f.suggestions[0]?.toLowerCase() === f.problem.toLowerCase().replace(/['’]s$/, "") || f.suggestions[0]?.toLowerCase() === f.problem.toLowerCase().replace(/-/g, "") || britishOf(f.problem, f.suggestions[0]) || text[f.end] === "-" || /^[a-z]{1,2}$/.test(f.problem) || f.problem.length <= 5 && /(?:\d\s?|\/)$/.test(text.slice(Math.max(0, f.start - 2), f.start)) || /^[a-z]{1,3}[A-Z]/.test(f.problem) || (!f.suggestions[0] || editDistance(f.problem.toLowerCase(), f.suggestions[0].toLowerCase()) >= 3) && INN_STEM.test(f.problem) || /[À-ÖØ-öø-ÿĀ-ž]/.test(f.problem) || (freq.get(f.problem.toLowerCase()) ?? 0) >= 3 || !!lexicon2?.(f.problem);
}
function vocabulary(text) {
  const freq = /* @__PURE__ */ new Map();
  for (const m of text.matchAll(/[A-Za-z][A-Za-z'’-]*[A-Za-z]/g)) {
    const w = m[0].toLowerCase();
    freq.set(w, (freq.get(w) ?? 0) + 1);
  }
  return freq;
}
var SHORT_WORDS = /* @__PURE__ */ new Set([
  "a",
  "an",
  "as",
  "at",
  "be",
  "by",
  "do",
  "go",
  "he",
  "if",
  "in",
  "is",
  "it",
  "me",
  "my",
  "no",
  "of",
  "on",
  "or",
  "so",
  "to",
  "up",
  "us",
  "we",
  "i",
  "am",
  "ok"
]);
function spacedHeading(text, start, end) {
  const before = /(?:^|\s)([A-Za-z]{1,2}) $/.exec(text.slice(Math.max(0, start - 4), start));
  const after = /^ ([A-Za-z]{1,2})(?:\s|$)/.exec(text.slice(end, end + 4));
  const frag = (m) => !!m && !SHORT_WORDS.has(m[1].toLowerCase()) && !/^[A-Z]{2}$/.test(m[1]) && (m.index > 0 || start - 4 <= 0 || /\s/.test(text[start - 4] ?? " ") || m[0].length === 4);
  return frag(before) || !!after && !SHORT_WORDS.has(after[1].toLowerCase());
}
function finalFilter(doc, text, zones, all, opt, lexicon2) {
  all = all.filter((f) => opt.levels.includes(f.level) && (f.code.startsWith("rule.citation.") || !zones.some(([a, b]) => f.start < b && a < f.end)) && !(isCapitalStart(f) && (startsLineAfterStop(doc, f.start) || frontMatterLineStart(doc, f.start))) && !(doc.joins?.some((j) => j > f.start && j < f.end) && /typo|boundary|spelling/.test(f.code)) && !(f.mqm === "linguistic/spelling" && spacedHeading(doc.text, f.start, f.end)) && !(f.mqm === "linguistic/spelling" && /^[a-z]{3,}[A-Z][a-z]{2,}$/.test(f.problem)) && !(/case|capitali[sz]ation/.test(f.code) && /^[A-Z]/.test(f.problem) && /[—:]\s*$/.test(doc.text.slice(Math.max(0, f.start - 2), f.start))) && !(f.code === "consistency.capitalisation" && startsPrintedLine(doc, f.start)) && !(f.mqm !== "linguistic/spelling" && f.code !== "rule.headingDot" && doc.labels?.some(([a, b]) => f.start < b && a < f.end)) && !(/capitali[sz]ation|casing/.test(f.code) && /^[A-Z]{2,}$/.test(f.problem)) && !(f.code === "harper.formatting" && f.problem === "-" && /\[[\d,\s–-]*$/.test(doc.text.slice(Math.max(0, f.start - 12), f.start))) && !(f.source !== "gector" && f.mqm !== "linguistic/spelling" && /^[A-Z][a-z]+$/.test(f.problem) && /^[A-Z][a-z]+$/.test(f.suggestions[0] ?? "") && f.suggestions[0].toLowerCase() !== f.problem.toLowerCase() && midSentence(doc.text, f.start)));
  all = all.filter((f) => !falseAlarm(text, f, lexicon2));
  if (opt.dialectAuto) {
    const ev = dialectEvidence(text);
    if (Math.max(ev.uk, ev.us) < 3)
      all = all.filter((f) => f.code !== "consistency.dialect");
  }
  const names = properNames(doc.text, lexicon2, opt.live);
  return all.filter((f) => !touchesName(f, names));
}
async function checkDocument(doc, engines, opt, onProgress) {
  const words = [...domainWords(opt.domains), ...opt.dictionary ?? []];
  if (words.length && engines.harper.importWords)
    await engines.harper.importWords(words);
  const { zones, text } = masked(doc);
  onProgress?.({ stage: "harper", done: 0, total: 1 });
  const harper = await runHarper(engines.harper, text, opt.live);
  if (opt.live && engines.lexicon)
    for (const f of harper) {
      if (f.suggestions.length || !/^[A-Za-z]{3,}$/.test(f.problem))
        continue;
      for (let i = f.problem.length - 1; i >= 0; i--) {
        const w = f.problem.slice(0, i) + f.problem.slice(i + 1);
        if (engines.lexicon(w.toLowerCase())) {
          f.suggestions = [w];
          break;
        }
      }
    }
  onProgress?.({ stage: "harper", done: 1, total: 1 });
  const freq = vocabulary(text);
  trace("harper-raw", harper, text);
  harper.forEach(fixCase);
  let all = harper.filter((f) => !spellingDoubtful(doc, text, f, freq, engines.lexicon, opt.live) && !(f.code === "harper.miscellaneous" && /^a$/i.test(f.problem) && doc.text[f.start - 1] === "("));
  for (const x of mechanicsRules(text)) {
    const hit = all.filter((y) => overlaps(x, y));
    if (hit.length && (hit.every((y) => y.level === 3) || x.code === "rule.headingDot" && hit.every((y) => y.code === "harper.formatting")))
      all = all.filter((y) => !hit.includes(y));
    if (!all.some((y) => overlaps(x, y)))
      all.push(x);
  }
  trace("after-mechanics", all, text);
  if (engines.gector && opt.levels.includes(2)) {
    const g = await engines.gector.lint(text, opt.gectorKeepConfidence ?? devKeep() ?? 0.7, (done, total) => onProgress?.({ stage: "gector", done, total }));
    trace("gector-raw", g, text);
    const accepted = new Set(words.map((w) => w.toLowerCase()));
    for (const x of g) {
      const after = text.slice(x.end, x.end + 2);
      if (/^['’]s$/.test(after) && x.suggestions[0]?.toLowerCase() === `${x.problem.toLowerCase()}s`) {
        x.end += 2;
        x.problem = text.slice(x.start, x.end);
        x.params = { ...x.params, problem: x.problem };
        x.code = "harper.spelling";
        x.mqm = "linguistic/spelling";
      }
    }
    for (const x of g) {
      tidyGector(text, x);
      if (x.code === "gector.replace" && PREPOSITION.test(x.problem) && PREPOSITION.test(x.suggestions[0] ?? ""))
        x.severity = "neutral";
    }
    all.push(...g.filter((x) => !all.some((y) => overlaps(x, y)) && !gectorDoubtful(text, x)).filter((x) => !(x.code === "gector.replace" && accepted.has(x.problem.toLowerCase()))));
  }
  if (opt.levels.includes(2))
    for (const x of citationPlacement(doc.text)) {
      const inside = (y) => overlaps(x, y) && y.start >= x.start - 1 && y.end <= x.end + 1;
      if (all.some((y) => overlaps(x, y) && !inside(y)))
        continue;
      for (let i = all.length - 1; i >= 0; i--)
        if (inside(all[i]))
          all.splice(i, 1);
      all.push(x);
    }
  onProgress?.({ stage: "rules", done: 0, total: 1 });
  if (opt.levels.includes(2))
    all.push(...patternRules(text, engines.lexicon).filter((x) => !all.some((y) => overlaps(x, y))));
  if (opt.levels.includes(2)) {
    const rules = consistencyRules(text, opt.dialect);
    all.push(...rules.filter((x) => !all.some((y) => overlaps(x, y))));
  }
  onProgress?.({ stage: "rules", done: 1, total: 1 });
  trace("before-final", all, text);
  all = finalFilter(doc, text, zones, all, opt, engines.lexicon);
  trace("final", all, text);
  all.sort((a, b) => a.start - b.start || a.end - b.end);
  const out = all.map((f, i) => ({ ...f, id: `f${i + 1}`, location: locate(doc, f.start, f.end) }));
  onProgress?.({ stage: "done", done: 1, total: 1 });
  return out;
}

// ../../packages/core/dist/engines/lexicon.js
var import_nspell = __toESM(require_lib(), 1);
function makeLexicon(dicts, extra = "") {
  const spells = dicts.map((d) => (0, import_nspell.default)(d.aff, d.dic));
  const more = new Set(extra.split("\n"));
  return (word) => {
    const w = word.replace(/[’]/g, "'");
    const known = (x) => more.has(x.toLowerCase()) || spells.some((s) => s.correct(x) || s.correct(x.toLowerCase()));
    if (known(w))
      return true;
    const stem = /^(.{4,})(?:es|s)$/.exec(w)?.[1];
    return !!stem && (known(stem) || known(w.slice(0, -1)));
  };
}

// ../../packages/core/dist/wire.js
function fromWire(w) {
  return {
    text: w.text,
    boxes: w.boxes.map((b) => b ? { page: b[0], line: b[1], x0: b[2], y0: b[3], x1: b[4], y1: b[5] } : null),
    lines: Int32Array.from(w.lines),
    pages: w.pages,
    pageSizes: w.pageSizes,
    words: w.words,
    joins: w.joins,
    sups: w.sups,
    labels: w.labels
  };
}

// src/server.ts
var PORT = Number(process.env.PORT ?? 8090);
var MODEL_DIR = (process.env.MODEL_DIR ?? "/models/gector-roberta-base-5k").replace(/\/?$/, "/");
var DICT_DIR = (process.env.DICT_DIR ?? "/srv/dict").replace(/\/?$/, "/");
var THREADS = Number(process.env.CHECK_THREADS ?? 2);
var require2 = createRequire(import.meta.url);
ort.env.wasm.wasmPaths = require2.resolve("onnxruntime-web/wasm").replace(/[^/]+$/, "");
ort.env.wasm.numThreads = THREADS;
var gectorP;
function gector() {
  gectorP ??= (async () => {
    env2.localModelPath = MODEL_DIR.replace(/[^/]+\/$/, "");
    env2.allowRemoteModels = false;
    env2.allowLocalModels = true;
    env2.useFSCache = false;
    const name = MODEL_DIR.replace(/\/$/, "").split("/").pop();
    const tokenizer = await AutoTokenizer.from_pretrained(name);
    const session = await ort.InferenceSession.create(new Uint8Array(readFileSync(MODEL_DIR + "model.int8.onnx")), { executionProviders: ["wasm"] });
    return new Gector({
      ort,
      session,
      tokenizer,
      labels: JSON.parse(readFileSync(MODEL_DIR + "labels.json", "utf8")),
      verbVocab: readFileSync(MODEL_DIR + "verb-form-vocab.txt", "utf8")
    });
  })().catch((e) => {
    console.error("model not loaded:", e);
    gectorP = void 0;
    return void 0;
  });
  return gectorP;
}
var lex;
function lexicon() {
  if (lex) return lex;
  const r = (n) => readFileSync(DICT_DIR + n, "utf8");
  let med = "";
  try {
    med = r("medical-words.txt");
  } catch {
  }
  return lex = makeLexicon([{ aff: r("en-us.aff"), dic: r("en-us.dic") }, { aff: r("en-gb.aff"), dic: r("en-gb.dic") }], med);
}
var harpers = /* @__PURE__ */ new Map();
function harperFor(dialect) {
  if (!harpers.has(dialect)) {
    const d = dialect === "uk" ? Dialect.British : dialect === "au" ? Dialect.Australian : dialect === "ca" ? Dialect.Canadian : Dialect.American;
    harpers.set(dialect, (async () => {
      const l = new LocalLinter({ binary, dialect: d });
      await l.setup();
      await tuneHarper(l);
      return l;
    })());
  }
  return harpers.get(dialect);
}
var queue = Promise.resolve();
createServer((req, res) => {
  if (req.method === "GET" && req.url === "/health") {
    void gector().then((g) => {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ ok: true, model: !!g }));
    });
    return;
  }
  if (req.method !== "POST" || req.url !== "/check") {
    res.writeHead(404);
    res.end();
    return;
  }
  const parts = [];
  req.on("data", (c) => parts.push(c));
  req.on("end", () => {
    let body;
    try {
      body = JSON.parse(Buffer.concat(parts).toString("utf8"));
    } catch {
      res.writeHead(400);
      res.end();
      return;
    }
    res.writeHead(200, { "Content-Type": "application/x-ndjson" });
    const line = (o) => res.write(JSON.stringify(o) + "\n");
    queue = queue.then(async () => {
      try {
        const doc = fromWire(body.doc);
        const opt = { ...body.opt, levels: (body.opt.levels ?? [1, 2]).filter((l) => l === 1 || l === 2) };
        const useModel = opt.levels.includes(2) && !opt.withoutModel;
        const [harper, g] = await Promise.all([harperFor(opt.dialect), useModel ? gector() : void 0]);
        let last = 0;
        const findings = await checkDocument(doc, { harper, gector: g, lexicon: lexicon() }, opt, (p) => {
          const t = Date.now();
          if (t - last > 400 || p.stage === "done") {
            last = t;
            line({ progress: p });
          }
        });
        line({ findings, model: !!g });
      } catch (e) {
        console.error("check failed:", e);
        line({ error: "failed" });
      }
      res.end();
    });
  });
}).listen(PORT, () => {
  console.log(`checker on :${PORT}`);
  void gector();
});
/*! Bundled license information:

is-buffer/index.js:
  (*!
   * Determine if an object is a Buffer
   *
   * @author   Feross Aboukhadijeh <https://feross.org>
   * @license  MIT
   *)
*/
