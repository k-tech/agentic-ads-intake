"""One-shot real client smoke checks. Does not change user MCP configuration."""
import json
import os
from pathlib import Path
import subprocess
import argparse
import tempfile
from app.models import Session, Credential, Audit, serialize
from app.auth import issue


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--client', choices=['all','codex','claude-code'], default='all')
    args=parser.parse_args()
    output=Path('.runtime');output.mkdir(exist_ok=True)
    with Session.begin() as db:
        row, token=issue(db,'acceptance@feedmob.com','client-smoke','api',scope='read')
        key_id=row.id
    env={**os.environ,'AI2993_SMOKE_TOKEN':token}
    configuration=json.dumps({'mcpServers':{'feedmob-intake':{'type':'http','url':'http://localhost:8000/mcp','headers':{'Authorization':'Bearer ${AI2993_SMOKE_TOKEN}'}}}})
    commands={
        'claude-code':['npx','--yes','--package','@anthropic-ai/claude-code','claude','--setting-sources','','--mcp-config',configuration,'--strict-mcp-config','mcp','list'],
        'codex':['codex','exec','--ignore-user-config','--ephemeral','--skip-git-repo-check','--sandbox','read-only','--json',
            '-c','mcp_servers.feedmob-intake.url="http://localhost:8000/mcp"',
            '-c','mcp_servers.feedmob-intake.bearer_token_env_var="AI2993_SMOKE_TOKEN"',
            '-c','mcp_servers.feedmob-intake.enabled_tools=["get_stats"]',
            '-c','mcp_servers.feedmob-intake.default_tools_approval_mode="writes"',
            'Perform an MCP connection acceptance test. Call the feedmob-intake get_stats tool exactly once. Report the returned item count. Do not use shell, read files, call other tools or make edits. If the MCP call fails, report the error without fallback.'],
    }
    try:
        for name, command in commands.items():
            if args.client!='all' and name!=args.client:continue
            try:
                if name=='claude-code':
                    with tempfile.TemporaryDirectory(prefix='claude-smoke-',dir=output.resolve()) as isolated:
                        isolated_env={**env,'CLAUDE_CONFIG_DIR':isolated}
                        cli=['npx','--yes','--package','@anthropic-ai/claude-code','claude']
                        add=subprocess.run(cli+['mcp','add-json','--scope','user','feedmob-intake',json.dumps(json.loads(configuration)['mcpServers']['feedmob-intake'])],
                            env=isolated_env,capture_output=True,text=True,timeout=30)
                        if add.returncode:
                            result=add
                        else:
                            result=subprocess.run(cli+['mcp','list'],env=isolated_env,capture_output=True,text=True,timeout=60)
                else:
                    result=subprocess.run(command,env=env,capture_output=True,text=True,timeout=120)
                stdout=result.stdout.replace(token,'[REDACTED]')
                stderr=result.stderr.replace(token,'[REDACTED]')
                (output/f'{name}-smoke.txt').write_text(stdout+'\n'+stderr)
                print(json.dumps({'client':name,'returncode':result.returncode,'stdout':stdout[-7000:],'stderr':stderr[-1500:]},ensure_ascii=False))
            except subprocess.TimeoutExpired:
                print(json.dumps({'client':name,'result':'timeout; not verified'}))
    finally:
        with Session.begin() as db:
            row=db.get(Credential,key_id);row.revoked=True
            db.add(Audit(actor='acceptance',action='credential.smoke-revoke',entity_id=row.id,snapshot=serialize(row)))


if __name__=='__main__':main()
