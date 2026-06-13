import subprocess
import sys

TEST_CASES = [
    {
        "id": 1,
        "name": "Switch Statement & Fallthrough",
        "code": """
let val = 2;
let output = "";
switch (val) {
    case 1:
        output += "one";
        break;
    case 2:
        output += "two";
    case 3:
        output += "three";
        break;
    default:
        output += "default";
}
console.log(output);
""",
        "expected": "twothree\n"
    },
    {
        "id": 2,
        "name": "Do-While Loop",
        "code": """
let count = 0;
do {
    count++;
} while (count < 3);
console.log(count);
""",
        "expected": "3\n"
    },
    {
        "id": 3,
        "name": "Array Advanced Operations (Map, Filter, Reduce)",
        "code": """
let arr = [1, 2, 3, 4, 5];
let doubled = arr.map(x => x * 2);
let even = doubled.filter(x => x % 4 === 0);
let sum = even.reduce((acc, val) => acc + val, 10);
console.log(doubled.join("-"));
console.log(even.join("-"));
console.log(sum);
""",
        "expected": "2-4-6-8-10\n4-8\n22\n"
    },
    {
        "id": 4,
        "name": "Array Methods (find, some, every, indexOf, includes, slice, splice)",
        "code": """
let arr = ["apple", "banana", "cherry"];
console.log(arr.find(x => x.startsWith("b")));
console.log(arr.some(x => x.includes("z")));
console.log(arr.every(x => x.length > 3));
console.log(arr.indexOf("cherry"));
console.log(arr.includes("banana"));

let sub = arr.slice(1, 3);
console.log(sub.join(", "));

let removed = arr.splice(1, 1, "blueberry", "blackberry");
console.log(arr.join(", "));
console.log(removed.join(", "));
""",
        "expected": "banana\nfalse\ntrue\n2\ntrue\nbanana, cherry\napple, blueberry, blackberry, cherry\nbanana\n"
    },
    {
        "id": 5,
        "name": "String Methods",
        "code": """
let s = "  JavaScript Rules!  ";
let trimmed = s.trim();
console.log(trimmed.toUpperCase());
console.log(trimmed.toLowerCase());
console.log(trimmed.substring(4, 10));
console.log(trimmed.slice(-6));
console.log(trimmed.replace("Rules", "Rocks"));
console.log("a-b-c".replaceAll("-", "/"));
console.log("hello".includes("ell"));
console.log("hello".startsWith("he"));
console.log("hello".endsWith("lo"));
console.log("hello".indexOf("l"));
""",
        "expected": "JAVASCRIPT RULES!\njavascript rules!\nScript\nRules!\nJavaScript Rocks!\na/b/c\ntrue\ntrue\ntrue\n2\n"
    },
    {
        "id": 6,
        "name": "Math Object",
        "code": """
console.log(Math.floor(4.9));
console.log(Math.ceil(4.1));
console.log(Math.round(4.5));
console.log(Math.abs(-7.2));
console.log(Math.max(10, 5, 20, 8));
console.log(Math.min(10, 5, 20, 8));
console.log(Math.pow(2, 5));
console.log(Math.sqrt(25));
console.log(Math.PI > 3);
""",
        "expected": "4\n5\n5\n7.2\n20\n5\n32\n5\ntrue\n"
    },
    {
        "id": 7,
        "name": "Date Object constructor & methods",
        "code": """
let d = new Date(2026, 5, 13, 12, 30, 45); // Month is 0-indexed (June)
console.log(d.getFullYear());
console.log(d.getMonth());
console.log(d.getDate());
console.log(d.getHours());
console.log(d.getMinutes());
console.log(d.getSeconds());
""",
        "expected": "2026\n5\n13\n12\n30\n45\n"
    },
    {
        "id": 8,
        "name": "Rest Parameters & Spread Operator",
        "code": """
function sumAll(first, ...others) {
    let sum = first;
    for (let i = 0; i < others.length; i++) {
        sum += others[i];
    }
    return sum;
}
let vals = [2, 3, 4];
console.log(sumAll(1, ...vals));
""",
        "expected": "10\n"
    },
    {
        "id": 9,
        "name": "Closures and Lexical Scope",
        "code": """
function makeCounter() {
    let count = 0;
    return function() {
        count++;
        return count;
    };
}
let counter = makeCounter();
console.log(counter());
console.log(counter());
""",
        "expected": "1\n2\n"
    },
    {
        "id": 10,
        "name": "Type Conversion & Coercion Rules",
        "code": """
console.log(5 == "5");
console.log(5 === "5");
console.log("5" + 2);
console.log("5" - 2);
console.log(true + true);
console.log(null == undefined);
console.log(null === undefined);
console.log(!"");
console.log(!0);
console.log(!"hello");
""",
        "expected": "true\nfalse\n52\n3\n2\ntrue\nfalse\ntrue\ntrue\nfalse\n"
    },
    {
        "id": 11,
        "name": "Set, isNaN, isFinite",
        "code": """
let s1 = new Set();
s1.add(10);
s1.add(20);
s1.add(10); // duplicate ignored
console.log(s1.has(20));
console.log(s1.has(30));
console.log(s1.size);
s1.delete(10);
console.log(s1.has(10));

let emails = ["rohit", "mohit", "rohit"];
let s2 = new Set(emails);
let unique_emails = [...s2];
console.log(unique_emails.join(", "));

console.log(isNaN(NaN));
console.log(isNaN("hello"));
console.log(isNaN(123));
console.log(isFinite(123));
console.log(isFinite(Infinity));
""",
        "expected": "true\nfalse\n2\nfalse\nrohit, mohit\ntrue\ntrue\nfalse\ntrue\nfalse\n"
    },
    {
        "id": 12,
        "name": "Advanced Array & Object features (lastIndexOf, flat, delete)",
        "code": """
let numbers = [10, 20, 30, 20, 40];
console.log(numbers.lastIndexOf(20));
console.log(numbers.lastIndexOf(99));

const nestedArray = [1, 2, [3, 4, [5, 6]]];
console.log(nestedArray.flat(1).join("-"));
console.log(nestedArray.flat(Infinity).join("-"));

let letters = ["a", "b", "c"];
delete letters[1];
console.log(letters.length);
console.log(letters[1] === undefined);
console.log(letters.join("-"));

let obj = { x: 1, y: 2 };
delete obj.x;
console.log(obj.x === undefined);
console.log(obj.y);
""",
        "expected": "3\n-1\n1-2-3-4-5,6\n1-2-3-4-5-6\n3\ntrue\na--c\ntrue\n2\n"
    },
    {
        "id": 13,
        "name": "Lecture 07 Objects & ES6 features (keys/values/entries, structuredClone, destructuring, symbols, computed properties)",
        "code": """
const user = { name: "Alice", age: 30, isStudent: true };
console.log(Object.keys(user).join("-"));
console.log(Object.values(user).join("-"));
console.log(Object.entries(user).map(e => e.join(":")).join("-"));

let o1 = { a: 1 };
let o2 = { b: 2 };
let o3 = Object.assign({}, o1, o2);
console.log(o3.a + o3.b);

let nested = { a: 1, b: { c: 2 }, d: new Date(2023, 0, 15) };
let clone = structuredClone(nested);
clone.b.c = 9;
console.log(nested.b.c);
console.log(clone.b.c);
console.log(clone.d.getFullYear());

const user2 = { id: 123, name2: "Bob", email: "bob@example.com" };
const { name2, email, role = "User" } = user2;
console.log(name2);
console.log(email);
console.log(role);

const scores = [98, 85, 100, 92];
const [winner, , thirdPlace] = scores;
console.log(winner);
console.log(thirdPlace);

let propName = "email";
const dynamicObj = {
  name: "Alice",
  [propName]: "alice@example.com"
};
console.log(dynamicObj.email);

const sym1 = Symbol("my_sym");
const sym2 = Symbol("my_sym");
console.log(sym1 === sym2);
console.log(sym1.toString());

const secretObj = { x: 1 };
secretObj[sym1] = "secret_val";
console.log(secretObj[sym1]);
console.log(Object.keys(secretObj).join("-"));
console.log(Object.getOwnPropertySymbols(secretObj).map(s => s.toString()).join("-"));
""",
        "expected": "name-age-isStudent\nAlice-30-true\nname:Alice-age:30-isStudent:true\n3\n2\n9\n2023\nBob\nbob@example.com\nUser\n98\n100\nalice@example.com\nfalse\nSymbol(my_sym)\nsecret_val\nx\nSymbol(my_sym)\n"
    },
    {
        "id": 14,
        "name": "Date Rollover, Setters & Date.now",
        "code": """
let d1 = new Date(2025, 1, 30); // Feb 30 -> Mar 2 (non-leap year)
console.log(d1.getFullYear() + "-" + d1.getMonth() + "-" + d1.getDate());

let d2 = new Date(2025, 8, 4); // Sept 4th
d2.setMonth(4); // May
console.log(d2.getFullYear() + "-" + d2.getMonth() + "-" + d2.getDate());

d2.setFullYear(2026, 11, 25); // Dec 25
console.log(d2.getFullYear() + "-" + d2.getMonth() + "-" + d2.getDate());

d2.setDate(32); // Dec 32 -> Jan 1
console.log(d2.getFullYear() + "-" + d2.getMonth() + "-" + d2.getDate());

let nowVal = Date.now();
console.log(typeof nowVal === "number" && nowVal > 0);
""",
        "expected": "2025-2-2\n2025-4-4\n2026-11-25\n2027-0-1\ntrue\n"
    },
    {
        "id": 15,
        "name": "Lecture 09 Callbacks, forEach, Set & Map, WeakMap & WeakSet",
        "code": """
const products = [
  { name: "Laptop", price: 1200 },
  { name: "Book", price: 30 }
];
let total = 0;
products.forEach(p => { total += p.price; });
console.log(total);

const set = new Set();
set.add(1).add(true).add(1);
console.log(set.size);
console.log(set.has(true));
console.log(set.has(1));

let setSum = 0;
set.forEach((val, key) => { if (typeof val === "number") setSum += val; });
console.log(setSum);

const map = new Map();
const objKey = { id: 1 };
map.set("name", "Alice").set(objKey, "metadata").set(1, "number_one").set(true, "bool_true");
console.log(map.size);
console.log(map.get("name"));
console.log(map.get(objKey));
console.log(map.get(1));
console.log(map.get(true));

for (let [k, v] of map) {
  if (typeof k === "string") console.log(k + ":" + v);
}

const wm = new WeakMap();
wm.set(objKey, "weak_val");
console.log(wm.has(objKey));
console.log(wm.get(objKey));
wm.delete(objKey);
console.log(wm.has(objKey));
try {
  wm.set("string_key", "invalid");
} catch(e) {
  console.log("WeakMap TypeError caught");
}

const ws = new WeakSet();
ws.add(objKey);
console.log(ws.has(objKey));
ws.delete(objKey);
console.log(ws.has(objKey));
try {
  ws.add(42);
} catch(e) {
  console.log("WeakSet TypeError caught");
}
""",
        "expected": "1230\n2\ntrue\ntrue\n1\n4\nAlice\nmetadata\nnumber_one\nbool_true\nname:Alice\ntrue\nweak_val\nfalse\nWeakMap TypeError caught\ntrue\nfalse\nWeakSet TypeError caught\n"
    }
]

def run_test_case(tc):
    print(f"Running TC-{tc['id']}: {tc['name']}...")
    proc = subprocess.Popen(
        [sys.executable, "interpreter.py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8"
    )
    stdout, stderr = proc.communicate(input=tc['code'])
    stdout_normalized = stdout.replace("\r\n", "\n")
    expected_normalized = tc['expected'].replace("\r\n", "\n")
    
    if proc.returncode != 0:
        print(f"[ERROR] Failed (Interpreter Error)")
        print(f"stderr:\n{stderr}")
        return False
        
    if stdout_normalized != expected_normalized:
        print(f"[FAIL] Failed (Output Mismatch)")
        print(f"Expected:\n{repr(expected_normalized)}")
        print(f"Got:\n{repr(stdout_normalized)}")
        return False
        
    print(f"[PASS] Passed!")
    return True

def main():
    all_passed = True
    for tc in TEST_CASES:
        if not run_test_case(tc):
            all_passed = False
        print("-" * 40)
        
    if all_passed:
        print("All comprehensive regression test cases passed successfully!")
        sys.exit(0)
    else:
        print("Some regression test cases failed.")
        sys.exit(1)

if __name__ == '__main__':
    main()
