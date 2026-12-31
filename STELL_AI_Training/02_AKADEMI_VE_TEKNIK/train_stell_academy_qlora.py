"""Manual Colab T4 training. No automatic launch on import."""
from pathlib import Path
import hashlib,json,argparse
from datetime import datetime,timezone

DATA='open_trainings/academy_sft.jsonl'
SHA='a4925e19c5b9dae7a10e0478061a142e8e0ca98f932fd6200199b4fa3a3be867'
ROLES=['user', 'assistant']
N=360
ADAPTER='stell_academy_logic'

def dataset(root):
    f=root/DATA
    if hashlib.sha256(f.read_bytes()).hexdigest()!=SHA:
        raise ValueError('Veri değişti. Eğitim durduruldu.')
    rows=[json.loads(line)['messages'] for line in f.read_text('utf8').splitlines()]
    if len(rows)!=N or any([m['role'] for m in r]!=ROLES or not all(m['content'].strip() for m in r) for r in rows):
        raise ValueError('Beklenmeyen eğitim biçimi')
    return rows

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--mode',choices=['check','dry-run','train'],default='check')
    mode=a.parse_args().mode
    root=Path(__file__).resolve().parent
    rows=dataset(root)
    print(ADAPTER,len(rows),'veri doğrulandı')
    if mode=='check':return
    import torch
    if not torch.cuda.is_available() or torch.cuda.get_device_properties(0).total_memory<12*1024**3:
        raise RuntimeError('Colab T4 seçin.')
    from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    name='Qwen/Qwen2.5-1.5B-Instruct'
    rev='989aa7980e4cf806f80c7fef2b1adb7bc71aa306'
    torch.manual_seed(83)
    tok=AutoTokenizer.from_pretrained(name,revision=rev)
    quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
    model=AutoModelForCausalLM.from_pretrained(name,revision=rev,quantization_config=quant,device_map={'':0},torch_dtype=torch.float16)
    model.config.use_cache=False
    model=prepare_model_for_kbit_training(model)
    model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0.05,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
    model.train()
    params=[p for p in model.parameters() if p.requires_grad]
    if not params or any('lora_' not in k for k,p in model.named_parameters() if p.requires_grad):raise RuntimeError('LoRA sınırı')
    opt=torch.optim.AdamW(params,lr=1e-4)
    def step(row):
        prefix=tok.apply_chat_template(row[:-1],tokenize=True,add_generation_prompt=True)
        full=tok.apply_chat_template(row,tokenize=True,add_generation_prompt=False)
        if full[:len(prefix)]!=prefix or not len(prefix)<len(full)<=1024:raise ValueError('Şablon veya uzunluk')
        x=torch.tensor([full],device='cuda')
        labels=x.clone()
        labels[:,:len(prefix)]=-100
        opt.zero_grad(set_to_none=True)
        loss=model(input_ids=x,attention_mask=torch.ones_like(x),labels=labels).loss
        if not torch.isfinite(loss): raise ArithmeticError('Kayıp')
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params,1.,error_if_nonfinite=True)
        return float(loss.detach())
    print('Ön kontrol',step(rows[0]))
    opt.zero_grad(set_to_none=True)
    if mode=='dry-run':return
    dest=root/'adapters'/ADAPTER/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    dest.mkdir(parents=True,exist_ok=False)
    for i,j in enumerate(torch.randperm(len(rows)).tolist(),1):
        loss=step(rows[j])
        opt.step()
        if i%10==0:print(i,loss)
    model.save_pretrained(dest,safe_serialization=True)
    if not (dest/'adapter_model.safetensors').stat().st_size:raise RuntimeError('Kayıt eksik')
    (dest/'COMPLETE.json').write_text(json.dumps(dict(steps=N,sha256=SHA,base=name,revision=rev)),encoding='utf8')
    print(dest)
if __name__=='__main__':main()
