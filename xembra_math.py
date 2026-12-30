"""Bounded local calculator. Parse only whitelisted syntax; never evaluate Python input."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

HELP = ("Try 7 plus 5, 1/3 + 1/6, 20% of 80, solve 2x + 3 = 11, "
        "area of a circle with radius 5, sin(30 degrees), mean of 2, 4, 9, "
        "probability of rolling a 6, differentiate x^3, or integrate x^2 from 0 to 3. "
        "Use x for calculus. Angles default to radians. Ask 'show steps' after an answer.")
NUM=r"(?:\d+(?:\.\d+)?|\.\d+)"
WORDS=dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),map(str,range(21))))

def normalize(text):
    q=" ".join(text.lower().replace("’","'").split()).rstrip("?.!")
    q=re.sub(r"^(?:please |can you |could you |hey xembra, )+","",q)
    q=re.sub(r"^(?:what is |what's |whats |how much is |calculate |compute |evaluate |find |give me )","",q)
    q=q.removeprefix("the ")
    q=re.sub(r"\b(?:"+"|".join(WORDS)+r")\b",lambda m:WORDS[m[0]],q)
    for a,b in [("×","*"),("÷","/"),("−","-"),("²","^2"),("³","^3"),("π","pi"),("°"," degrees"),("multiplied by","*"),("divided by","/"),("to the power of","^"),("squared","^2"),("cubed","^3"),("plus","+"),("minus","-"),("times","*"),("percent","%")]:
        q=re.sub(r"\b"+a+r"\b",b,q) if a.isalpha() or " " in a else q.replace(a,b)
    q=re.sub(r"^([a-z]+) of (?:the )?numbers? ",r"\1 of ",q)
    q=re.sub(r"^(\d+) (?:out of|over) (\d+)$",r"\1/\2",q)
    q=re.sub(r"^(sin|cos|tan) ([-\d.]+(?: degrees?)?)$",r"\1(\2)",q)
    q=re.sub(r"^(\d+) (?:by|x) (\d+)$",r"\1*\2",q)
    return q.strip()

class Calculator:
    def __init__(self):
        self.last=None

    def reply(self,text):
        raw=text.lower().strip().rstrip("?!.")
        if raw in ("/math","/math help"):
            return HELP
        if raw in ("show steps","show your work","/steps","how did you get that","explain the answer"):
            return self.last or "Give me a math problem first."
        explicit=raw.startswith("/math ")
        q=normalize(raw[6:] if explicit else raw)
        steps=q.startswith("show steps for ") or q.endswith(" step by step")
        q=q.removeprefix("show steps for ").removesuffix(" step by step")
        if not explicit and (" means " in q or raw.startswith("/")): return None
        if not explicit and not (
            re.match(r"^(?:solve |simplify |expand |factor |integrate |differentiate |derivative of |integral of |square root of |sqrt\(|sin\(|cos\(|tan\(|log\(|abs\(|(?:area|circumference|perimeter|volume) of |(?:mean|average|median|mode|variance|standard deviation|probability) of )",q)
            or re.fullmatch(r"[\d\s.+*/^()%=,-]*(?:(?:x|pi|sin|cos|tan|sqrt|degrees?|of|log|abs)[\d\s.+*/^()%=,-]*)*",q) and re.search(r"\d",q) and re.search(r"[+*/^%=-]|\d\s*x\s*\d",q)
            or re.match(r"(?:if )?(?:i|you|we|[a-z]+) (?:have|has|had) \d+ .+how many",q)
            or re.fullmatch(r"\d+ (?:bags|boxes|packs|groups) of \d+ [a-z]+",q)
        ):
            return None
        self.last=None
        if len(q)>300:
            return "Please give me one shorter expression at a time."
        try:
            result=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve())],
                input=q,encoding="utf8",capture_output=True,timeout=9,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if result.returncode:
                return "My local calculator couldn't start."
            answer,work=json.loads(result.stdout)
        except subprocess.TimeoutExpired:
            return "That calculation took too long. Try a smaller expression."
        except (OSError,ValueError):
            return "I couldn't read the calculator result."
        self.last=work
        return work if steps and work else answer

def fmt(v):
    return str(v).replace("**","^")

def expression(source,work):
    source=re.sub(r"(?<=\d)\s*x\s*(?=\d)","*",source)
    source=re.sub(r"(?<=\d)(?=x\b|pi\b|\()","*",source)
    source=re.sub(r"\bdegrees?\b","*pi/180",source).replace("^","**")
    source=re.sub(r"(?<=\d)\s*%\s*(?:of\s*)?",lambda m:"/100*" if "of" in m[0] else "/100",source)
    if not re.fullmatch(r"[a-z0-9.+*/() -]+",source) or re.search(r"\d{19}",source):
        raise ValueError
    tree=ast.parse(source.strip(),mode="eval")
    if source.count("**")>6 or len(list(ast.walk(tree)))>85:
        raise ValueError
    def visit(node):
        if isinstance(node,ast.Constant) and type(node.value) in (int,float):
            literal=ast.get_source_segment(source.strip(),node)
            if re.fullmatch(NUM,literal):
                return sp.Rational(literal)
        if isinstance(node,ast.Name) and node.id in ("x","pi"):
            return x if node.id=="x" else sp.pi
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            a=visit(node.operand)
            return -a if isinstance(node.op,ast.USub) else a
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and len(node.args)==1 and not node.keywords:
            f={"sin":sp.sin,"cos":sp.cos,"tan":sp.tan,"log":sp.log,"sqrt":sp.sqrt,"abs":sp.Abs}[node.func.id]
            v=f(visit(node.args[0]))
        elif isinstance(node,ast.BinOp):
            a,b=visit(node.left),visit(node.right)
            if isinstance(node.op,ast.Add): v=a+b
            elif isinstance(node.op,ast.Sub): v=a-b
            elif isinstance(node.op,ast.Mult): v=a*b
            elif isinstance(node.op,ast.Div):
                if b==0: raise ZeroDivisionError
                if b.has(x): raise ValueError
                v=a/b
            elif isinstance(node.op,ast.Pow):
                if a.has(x) and a.is_polynomial(x) and a!=0 and a.as_poly(x).degree()*abs(b)>30: raise ValueError
                if not b.is_Integer or abs(b)>100 or (a.has(x) and (b<0 or b>12)):
                    raise ValueError
                if a.is_Rational and max(int(a.p).bit_length(),int(a.q).bit_length())*abs(b)>2048:
                    raise ValueError
                v=a**b
            else: raise ValueError
        else: raise ValueError
        if v.has(sp.zoo,sp.nan,sp.oo,-sp.oo) or v.is_real is False or len(str(v))>250:
            raise ValueError
        step=fmt(ast.get_source_segment(source.strip(),node))+" = "+fmt(v)
        if not v.has(x) and len(work)<10:
            work.append(step)
        return v
    return visit(tree.body)

def calculate(q):
    work=[]
    def finish(v):
        out=fmt(v)
        if not v.has(x) and not v.is_Rational:
            out+=" (about "+str(v.evalf(7))+")"
        return out, ". ".join(work+["Answer: "+out])
    m=re.fullmatch(r"(?:if )?(\w+) (?:have|has|had) (\d+) ([a-z]+) (?:and )?(?:(?:i|you|we|they|she|he) )?(get|gets|buy|buys|lose|loses|give away|eat|eats|sell|spend) (\d+)(?: (more|[a-z]+))?[,.; ]+how many .+",q)
    if m:
        if m[6] and m[6] not in ("more",m[3]): raise ValueError
        sign="+" if m[4] in ("get","gets","buy","buys") else "-"
        q=m[2]+sign+m[5]
        work.append("Start with "+m[2]+" "+m[3]+", then "+("add " if sign=="+" else "subtract ")+m[5])
    m=re.fullmatch(r"(\d+) (?:bags|boxes|packs|groups) of (\d+) [a-z]+",q)
    if m: q=m[1]+"*"+m[2]
    m=re.fullmatch(r"(mean|average|median|mode|variance|standard deviation) of (.+)",q)
    if m:
        nums=re.split(r"[, ]+",m[2].replace(" and "," "))
        if not all(re.fullmatch("-?"+NUM,n) for n in nums): raise ValueError
        ns=sorted(map(sp.Rational,nums)); n=len(ns); avg=sum(ns)/n
        work.append("In order: "+", ".join(map(fmt,ns)))
        if m[1]=="median":
            work.append("Take the middle value or average the middle pair")
            return finish((ns[(n-1)//2]+ns[n//2])/2)
        if m[1]=="mode":
            count=max(ns.count(v) for v in ns)
            modes=sorted({v for v in ns if ns.count(v)==count})
            out="No repeated value" if count==1 else ", ".join(map(fmt,modes))
            return out,"Highest frequency: "+str(count)+". "+out
        work.append(f"Mean = {sum(ns)} / {n} = {avg}")
        if m[1] in ("mean","average"): return finish(avg)
        var=sum((v-avg)**2 for v in ns)/n
        work.append("Population variance = average squared deviation = "+fmt(var))
        if m[1]=="standard deviation": work.append("Take the square root")
        return finish(sp.sqrt(var) if m[1]=="standard deviation" else var)
    m=re.fullmatch(r"probability of (\d+) (?:out of|in) (\d+)",q)
    if m:
        good,total=map(int,m.groups())
        if not 0<=good<=total or total==0: raise ValueError
        work.append(f"Divide {good} favorable outcomes by {total} equally likely outcomes")
        return finish(sp.Rational(good,total))
    m=re.fullmatch(r"probability of (?:rolling (?:a |an )?(even|odd|[1-6])(?: number)?(?: on a (?:fair )?(?:die|dice))?|(?:getting |flipping )?(heads|tails)(?: on a coin)?)",q)
    if m:
        total=2 if m[2] else 6
        hits=3 if m[1] in ("even","odd") else 1
        work.append(f"Assuming a fair {'coin' if total==2 else 'six-sided die'}, {hits} favorable outcomes out of {total}")
        return finish(sp.Rational(hits,total))
    m=re.fullmatch(r"(area|volume|circumference|perimeter) of (?:a |an )?(circle|rectangle|triangle|square|sphere|cube) (.+)",q)
    if m:
        formula={"area circle":"pi*r^2","circumference circle":"2*pi*r","area rectangle":"a*b","perimeter rectangle":"2*(a+b)","area triangle":"a*b/2","area square":"a^2","perimeter square":"4*a","volume sphere":"4*pi*r^3/3","volume cube":"a^3"}[m[1]+" "+m[2]]
        units=re.findall(r"\b(?:cm|mm|m|km|ft|inches|meters|feet)\b",m[3])
        if len(set(units))>1: raise ValueError
        dims=re.sub(r"\b(?:with|radius|of|base|height|length|width|and|by|side|x|cm|mm|m|km|ft|inches|meters|feet)\b|[,=]"," ",m[3]).split()
        if len(dims)!=1+int("b" in formula) or not all(re.fullmatch(NUM,d) for d in dims): raise ValueError
        work.append(m[1].capitalize()+" = "+formula)
        q=formula.replace("r",dims[0]).replace("a",dims[0]).replace("b",dims[-1])
        if units:
            out,steps=finish(expression(q,work))
            unit=" "+{"area":"square ","volume":"cubic "}.get(m[1],"")+units[0]
            return out+unit,steps+unit
    if q.startswith("square root of "): q="sqrt("+q[15:]+")"
    q=q.removeprefix("solve for x ").removeprefix("solve ")
    if "=" in q:
        left,right=q.split("=")
        a,b=expression(left,work),expression(right,work)
        poly=sp.Poly(a-b,x)
        if poly.degree()>2: raise ValueError
        work.append("Move everything to the left: "+fmt(poly.as_expr())+" = 0")
        if poly.is_zero: ans="All real x"
        elif poly.degree()==0: ans="No solution"
        else:
            if poly.degree()==1:
                u,v=poly.all_coeffs()
                work.append(f"Isolate x: x = ({-v}) / ({u})")
            else:
                u,v,w=poly.all_coeffs()
                work.append(f"Use the quadratic formula with a = {u}, b = {v}, c = {w}. Discriminant = {v*v-4*u*w}")
            roots=sp.solve(poly.as_expr(),x)
            ans=" or ".join("x = "+fmt(z) for z in roots if z.is_real)
            ans=ans or "No real solution"
        return ans,". ".join(work+[ans])
    m=re.fullmatch(r"(differentiate|derivative of|integrate|integral of|expand|factor|simplify) (.+?)(?: from (-?\d+) to (-?\d+))?",q)
    if m:
        v=expression(m[2].removesuffix(" dx"),work)
        if m[3] and not m[1].startswith("i"): raise ValueError
        if m[1].startswith("d"):
            out=sp.diff(v,x)
            work.append("Differentiate each term with respect to x")
            if v.is_polynomial(x):
                work.extend("d/dx ("+fmt(t)+") = "+fmt(sp.diff(t,x)) for t in v.as_ordered_terms())
            return finish(out)
        if m[1].startswith("i"):
            if not v.is_polynomial(x) and v not in (sp.sin(x),sp.cos(x)): raise ValueError
            F=sp.integrate(v,x)
            work.append("Antiderivative F(x) = "+fmt(F))
            if m[3]:
                lo,hi=int(m[3]),int(m[4])
                work.append(f"Subtract F({lo}) from F({hi})")
                return finish(F.subs(x,hi)-F.subs(x,lo))
            return fmt(F)+" + C",". ".join(work)+". Add the integration constant C."
        work.append(m[1].capitalize()+" "+fmt(v))
        return finish({"expand":sp.expand,"factor":sp.factor,"simplify":sp.simplify}[m[1]](v))
    return finish(expression(q,work))

if __name__=="__main__":
    import sympy as sp
    x=sp.Symbol("x",real=True)
    try:
        result=calculate(sys.stdin.read())
    except ZeroDivisionError:
        result=("Division by zero is undefined.",None)
    except (ValueError,TypeError,KeyError,SyntaxError,ArithmeticError,NotImplementedError,sp.PolynomialError,RecursionError):
        result=("I couldn't solve that as written. Try /math for examples.",None)
    print(json.dumps(result))

