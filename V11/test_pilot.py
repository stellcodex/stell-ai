"""Offline smoke test. Two local Qwen tokenizer folders are required."""
import sys,json,hashlib,base64,gzip,tempfile
from pathlib import Path
if __name__ != "__main__":
    __test__ = False
else:
    from behavior import generate
    from transformers import Qwen2TokenizerFast,TrainerCallback
    nb=json.loads(Path('T4.ipynb').read_text())
    code=''.join(nb['cells'][2]['source'][1:])
    compile(code,'pilot','exec')
    for j in (1,3):compile(''.join(nb['cells'][j]['source']),'cell','exec')
    exec(code[code.index('import shutil'):code.index('digest=hashlib')].split('raw=gzip')[0])
    for folder in sys.argv[1:]:
        limit=384
        tok=Qwen2TokenizerFast.from_pretrained(folder)
        exec(code[code.index('raw=gzip'):code.index('digest=hashlib')])
        assert data==generate(Path('.'))
        for split in data.values():
            for i,s,q,a in split:
                if a.startswith('{'): assert json.loads(a)['name'] in ['rag.search','python.calculate','cad.inspect']
        shutil.rmtree(work)
    assert len(sys.argv)==3
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        src=root/'src'
        src.mkdir()
        for f in ['adapter_model.safetensors','adapter_config.json','optimizer.pt','scheduler.pt','rng_state.pth','scaler.pt']:
            (src/f).write_bytes(b'test')
        for step in [4,8]:
            (src/'trainer_state.json').write_text(json.dumps(dict(global_step=step)))
            p=publish(src,root,step)
        (p/'optimizer.pt').write_bytes(b'corrupt')
        (root/'checkpoint-12-missing').mkdir()
        assert Path(restore(root,root)).name=='checkpoint-4'
    print('OK')
    
    from transformers import Qwen2ForCausalLM,Qwen2Config,TrainingArguments,Trainer,DataCollatorForSeq2Seq
    from peft import get_peft_model,LoraConfig
    import torch
    torch.set_num_threads(2)
    with tempfile.TemporaryDirectory() as t:
        def trainer(steps):
            model=Qwen2ForCausalLM(Qwen2Config(vocab_size=len(tok),hidden_size=16,intermediate_size=32,num_hidden_layers=1,num_attention_heads=2,num_key_value_heads=1,use_cache=False))
            model=get_peft_model(model,LoraConfig(task_type='CAUSAL_LM',r=4,target_modules=['q_proj','v_proj']))
            args=TrainingArguments(output_dir=t,use_cpu=True,max_steps=steps,save_steps=1,per_device_train_batch_size=1,gradient_checkpointing=True,gradient_checkpointing_kwargs={'use_reentrant':False},report_to='none',disable_tqdm=True)
            return Trainer(model=model,args=args,train_dataset=train[:3],processing_class=tok,data_collator=DataCollatorForSeq2Seq(tok,pad_to_multiple_of=8))
        trainer(1).train()
        assert trainer(2).train(resume_from_checkpoint=t+'/checkpoint-1').global_step==2
        print('CPU resume OK')
