#!/usr/bin/env python3
"""Claude Code PreToolUse hook for Bash: refuse to sit in the shell for half a minute or more waiting on local work.

Refused: a foreground command that sleeps >= LIMIT seconds in total, or an unbounded sleep loop. Settling a device or server
for a few seconds, bounded short polls, and commands run with run_in_background are untouched.

Changed: Claude Code gives a command that contains `<` (heredoc, redirect) a stdin that never ends, so a stray `cat` or
`powershell.exe` hangs. Such a command starts with an empty stdin instead; its own redirects still apply.
"""
import json,re,sys
MSG=("This would block the shell on a sleep of 30 s or more. Wait with the harness instead:\n"
"- New work: run the command itself with run_in_background: true.\n"
"- Work already detached with & or nohup: run `tail --pid=<PID> -f /dev/null` with run_in_background: true.\n"
"- Then do other useful work. When only waiting is left, call t3_background_wait with the task ID if that tool exists, and end your turn. "
"You are woken when the task exits, in delegated threads too.\n"
"- Several short sleeps in a row are the same wait: use the task. A sleep under 30 s is for a device or server that must settle.")
LIMIT=30
UNIT=dict(s=1,m=60,h=3600,d=86400)
def strip(c):
    """Drop heredoc bodies and quoted text (a script being written is not a wait), but look inside `bash -c`."""
    c=re.sub(r"<<-?\s*(['\"]?)(\w+)\1.*?\n\2(?=\n|$)",'<<X',c,flags=re.S)
    q=r"'[^']*'|\"(?:\\.|[^\"\\])*\""
    c=re.sub(r"\b(?:ba|z)?sh\s+-l?c\s+("+q+")",lambda m:'( '+m[1][1:-1].replace('\\$','$').replace('\\"','"')+' )',c,flags=re.S)
    return re.sub(q,"''",c,flags=re.S)
def count(head):
    """How often a loop header can run; None when it has no bound."""
    m=re.search(r'\bin\s+\$\(\s*seq\s+(?:-\w+\s+)?(\d+)(?:\s+(\d+))?(?:\s+(\d+))?',head)
    if m:
        a=[int(x) for x in m.groups() if x]; return a[0] if len(a)==1 else max(0,a[1]-a[0]+1) if len(a)==2 else max(0,(a[2]-a[0])//max(1,a[1])+1)
    m=re.search(r'\{(\d+)\.\.(\d+)\}',head)
    if m: return abs(int(m[2])-int(m[1]))+1
    m=re.search(r'\bin\s+([^;\n]+)',head)
    return len(m[1].split()) if m and re.match(r'for\b',head) else None
def seconds(c):
    """Longest total sleep of the command in seconds; inf for an unbounded loop."""
    c=strip(c); tot=0; stack=[]
    for m in re.finditer(r'(?:^|(?<=[;&|\n({])|(?<=\bdo)|(?<=\bthen)|(?<=\belse))\s*(?:do\s+|then\s+|else\s+)?((?:for|while|until)\b[^\n;]*(?:;\s*do\b|\n\s*do\b)?)|(?:^|(?<=[;&|\n(\s]))sleep\s+(\d*\.?\d+)([smhd]?)(?=[\s;&|)]|$)|(?:^|(?<=[;&|\n\s]))(done)\b',c):
        if m[1]: stack.append(count(m[1]))
        elif m[4]: stack and stack.pop()
        else:
            if re.match(r'\s*&(?!&)',c[m.end():]): continue
            s=float(m[2])*UNIT[m[3] or 's']
            for n in stack: s=float('inf') if n is None else s*n
            tot+=s
    lim=re.match(r'\s*timeout\s+(\d+)',c)
    return min(tot,float(lim[1])) if lim else tot
def main():
    i=json.load(sys.stdin).get('tool_input') or {}
    c=i.get('command') or ''
    if not i.get('run_in_background') and seconds(c)>=LIMIT: o=dict(permissionDecision='deny',permissionDecisionReason=MSG)
    elif '<' in c: o=dict(updatedInput={**i,'command':'exec </dev/null\n'+c})
    else: return
    print(json.dumps(dict(hookSpecificOutput=dict(hookEventName='PreToolUse',**o))))
if __name__=='__main__': main()
