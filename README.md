# ASTra-JS: Pure Python JavaScript Interpreter

ASTra-JS is a lightweight, pure Python JavaScript interpreter. It parses JavaScript source code into an Abstract Syntax Tree (AST) using the `esprima` parser and executes it entirely in Python. By walking the AST node-by-node and implementing ES6 coercion, scoping, and standard library behaviors natively, ASTra-JS executes JavaScript code without relying on external JS engines like Node.js or V8.

## Key Features

### 1. Scoping, Variables & Closures
* Lexical scoping for block-scoped variables (`let`, `const`) and function-scoped variables (`var`).
* Support for hoisting `var` declarations out of blocks to the nearest enclosing function or global scope.
* Full closure support, preserving the declaring lexical environment.

### 2. Standard ES6 Collections
* **Map**: Complete implementation supporting `set`, `get`, `has`, `delete`, `clear`, `keys`, `values`, `entries`, `forEach`, and `size`. Features compliant SameValueZero key comparisons (no primitive-to-boolean collisions).
* **Set**: List-backed unique collection that supports arbitrary objects/arrays as values without hashability exceptions, plus `add`, `has`, `delete`, `clear`, `forEach`, and standard iterators.
* **WeakMap & WeakSet**: Restricted weak-reference collections enforcing object-only key/value validations (throwing `TypeError` on primitives).
* Full support for iterating (via `for...of`), spreading, and destructuring Map and Set collections.

### 3. Date & Time Engine
* Component auto-rollover logic (e.g., February 30 automatically normalizes to March 2).
* Native support for all component mutator setters: `setTime`, `setFullYear`, `setMonth`, `setDate`, `setHours`, `setMinutes`, `setSeconds`, `setMilliseconds`.
* Native static `Date.now()`.
* Timezone-aware ISO-8601 parsing, converting UTC input strings to naive datetimes in the local system timezone.

### 4. Arrays, Strings & Objects
* **Array**: Support for all ES6 prototype methods including `push`, `pop`, `shift`, `unshift`, `slice`, `splice`, `concat`, `includes`, `indexOf`, `lastIndexOf`, `flat`, `reverse`, `join`, `sort`, `map`, `filter`, `reduce`, `find`, `some`, `every`, and `forEach`.
* **String**: Native string prototype bindings like `split`, `replace`, `replaceAll`, `substring`, `slice`, `trim`, `toUpperCase`, `toLowerCase`, `includes`, `startsWith`, `endsWith`, `indexOf`.
* **Object**: Static helpers `Object.keys`, `Object.values`, `Object.entries`, `Object.assign`, and `Object.getOwnPropertySymbols`.
* Destructuring declarations and assignments (array/object patterns, defaults, rest elements, renames).
* Computed property names in object literals.
* ES2022 `structuredClone()` for deep copying nested structures, including circular reference detection.

### 5. Control Flow & Try-Catch
* Conditions (`if...else`), switch-case fallthrough, loops (`for`, `for...of`, `for...in`, `while`, `do...while`), and standard control flow directives (`break`, `continue`, `return`).
* **Try-Catch**: TryStatement support (`try...catch...finally`) with error parameter scope isolation, safely bypassing control flow exceptions.

---

## Prerequisites

ASTra-JS requires Python 3.8 or higher. The only external dependency is the pure Python `esprima` parser.

Install `esprima` via pip:
```bash
pip install esprima
```

---

## Usage Guide

### Running a JavaScript File
To execute a JavaScript file, run the interpreter script and pass the file path as an argument:
```bash
python interpreter.py path/to/your/script.js
```

### Piping via Standard Input
You can feed JavaScript code directly to the interpreter using stdin:
```bash
echo "console.log(10 + 20);" | python interpreter.py
```

### Running the Regression Tests
The project contains two pre-configured test suites:

1. **Baseline Tests**: Verifies core operations (even/odd check, loops, Armstrong numbers, array reverse, palindrome check).
   ```bash
   python run_tests.py
   ```

2. **Comprehensive Tests**: Runs 15 rigorous test cases verifying scoping, prototypes, structured cloning, date rollover, and ES6 collections.
   ```bash
   python run_comprehensive_tests.py
   ```

---

## Executing Custom Test Cases

You can test ASTra-JS with custom JavaScript cases.

### Creating a Custom Script
1. Create a file named `my_test.js` in the directory:
   ```javascript
   const map = new Map();
   map.set("a", 1).set("b", 2);
   
   for (let [k, v] of map) {
       console.log("Key: " + k + ", Value: " + v);
   }
   ```
2. Run it using:
   ```bash
   python interpreter.py my_test.js
   ```

### Executing Code with Browser Stubs
If your custom script depends on browser globals (like `window`, `document`, `document.getElementById`, or basic class list manipulation), the interpreter provides built-in resilient mocks, allowing DOM-based scripts to execute cleanly:
```javascript
// This runs successfully in ASTra-JS:
const element = document.getElementById("my-btn");
element.classList.add("active");
console.log("Mocked element retrieved successfully.");
```
