#!/usr/bin/env python3
"""Create an Azure DevOps work item through a guarded dry-run-first POST.

Purpose: Create work items.
Inputs: CLI flags and ADO_ORGANIZATION/ADO_PROJECT environment variables.
Outputs: Dry-run JSON or guarded API response.
Side effects: POSTs to Azure DevOps only with --confirm.
Requires Python 3.9+, standard library only. Run with: python scripts/create-work-item.py
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ado_lib as lib

def main():
    if "--help" in sys.argv[1:]:
        print("usage: create-work-item.py [--organization ORG] [--project PROJECT] --type TYPE --title TITLE [--description TEXT | --description-file FILE] [--markdown] [--fields-json JSON] [--confirm]")
        return 0
    organization=os.environ.get('ADO_ORGANIZATION',''); project=os.environ.get('ADO_PROJECT',''); typ=''; title=''; description=''; description_file=None; fields='{}'; confirm=False
    args=sys.argv[1:]; i=0
    names={'--organization':'organization','--project':'project','--type':'typ','--title':'title','--description':'description','--description-file':'description_file','--fields-json':'fields'}
    markdown = False
    while i<len(args):
        a=args[i]
        if a=='--markdown': markdown=True; i+=1; continue
        if a=='--confirm': confirm=True; i+=1; continue
        if a in names:
            if i+1>=len(args): val=''; i+=1
            else: val=args[i+1]; i+=2
            if names[a]=='organization': organization=val
            elif names[a]=='project': project=val
            elif names[a]=='typ': typ=val
            elif names[a]=='title': title=val
            elif names[a]=='description': description=val
            elif names[a]=='description_file': description_file=val
            else: fields=val
            continue
        print(f'Unknown argument: {a}', file=sys.stderr); return 1
    description=lib.outgoing_text(description, description_file, 'description')
    lib.refuse_credential(title, 'title')
    missing=[n for n,v in [('organization',organization),('project',project),('type',typ),('title',title)] if not v]
    if missing: lib.emit_blocker('MISSING_INPUT',missing,'Provide the missing values before creating a work item.')
    try: extra=json.loads(fields)
    except Exception: lib.emit_error('PARSE_FAILED','parse','--fields-json must be a JSON object.','Pass fields as \'{"System.Tags":"tag"}\' or omit --fields-json.')
    if not isinstance(extra,dict): lib.emit_error('PARSE_FAILED','parse','--fields-json must be a JSON object.','Pass fields as \'{"System.Tags":"tag"}\' or omit --fields-json.')
    for value in extra.values(): lib.refuse_credential(value if isinstance(value,str) else json.dumps(value), 'field value')
    if confirm: lib.require_pat()
    url=f'https://dev.azure.com/{lib.quote_segment(organization, name="organization")}/{lib.quote_segment(project, name="project")}/_apis/wit/workitems/${lib.quote_segment(typ, name="type")}?api-version=7.1'
    body=[{'op':'add','path':'/fields/System.Title','value':title}]
    if description:
        field='Microsoft.VSTS.TCM.ReproSteps' if typ=='Bug' else 'System.Description'
        body.append({'op':'add','path':'/fields/'+field,'value':description})
        if markdown:
            body.append({'op':'add','path':'/multilineFieldsFormat/'+field,'value':'Markdown'})
    elif markdown:
        lib.emit_error('PARSE_FAILED','parse','--markdown requires --description or --description-file.','Supply Markdown text.')
    body += [{'op':'add','path':'/fields/'+k,'value':v} for k,v in extra.items()]
    if not confirm:
        print(json.dumps({'action_type':'create-work-item','dry_run':True,'requires_confirmation':True,'risk':'high','method':'POST','url':url,'content_type':'application/json-patch+json','required_scopes':['Work Items: Read & write','OAuth: vso.work_write'],'body':body})); return 0
    out=lib.http_write_json('POST','application/json-patch+json',url,json.dumps(body).encode(),label='create work item'); print(out); return 0
if __name__=='__main__': sys.exit(main())
