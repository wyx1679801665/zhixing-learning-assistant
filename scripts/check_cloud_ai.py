"""Explicitly run one small billable synthetic request. Never print provider responses or keys."""
import argparse
import os
from pathlib import Path
import sys
import tempfile

parser=argparse.ArgumentParser()
parser.add_argument('provider',choices=['dashscope','deepseek','openai'])
parser.add_argument('model')
parser.add_argument('--confirm-billable',action='store_true',required=True)
args=parser.parse_args()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
with tempfile.TemporaryDirectory() as d:
    os.environ['ZHIXING_DATA']=d
    from app.api.ai_setup import Probe,check
    from app.services.ai_runtime import PROVIDERS,daily
    from fastapi import HTTPException
    if not os.getenv(PROVIDERS[args.provider][0]):
        raise SystemExit('Missing provider environment variable')
    try:
        result=check(Probe(provider=args.provider,model=args.model),'',{})
        print(result,'tokens',daily()[0]['tokens'])
    except HTTPException as exc:
        raise SystemExit(exc.detail.get('code','provider_error')) from None
    except Exception:
        raise SystemExit('Probe failed; no secrets logged') from None
