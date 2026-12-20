import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from jarvis import Orchestrator, ROLES, OpenAIProvider, GeminiProvider, MockProvider

class Tests(unittest.TestCase):
    def test_workflow(self):
        r=Orchestrator().run('test'); self.assertEqual(set(r['results']),set(ROLES)); self.assertEqual(len(r['events']),16); self.assertEqual([e['seq'] for e in r['events']],list(range(1,17)))
    def test_context(self):
        r=Orchestrator().run('test'); self.assertIn('Developer',r['results']['Debugger']); self.assertIn('QA Engineer',r['results']['Technical Writer'])
    def test_invalid(self):
        for task in ('','  ',None,'x'*2001):
            with self.assertRaises(ValueError): Orchestrator().run(task)
    def test_single_run(self):
        o=Orchestrator(); o.run('test'); self.assertRaises(RuntimeError,o.run,'test')
    def test_callback(self):
        captured=[]; r=Orchestrator(captured.append).run('test'); self.assertEqual(captured,r['events'])
    def test_stage_order(self):
        e=Orchestrator().run('test')['events']; self.assertLess(max(x['seq'] for x in e if x['agent']=='Developer'),min(x['seq'] for x in e if x['agent']=='QA Engineer'))
    def test_failure_blocks_next_stage(self):
        p=MockProvider(); p.generate=Mock(side_effect=RuntimeError('bad')); o=Orchestrator(provider=p)
        with self.assertRaises(RuntimeError): o.run('test')
        self.assertEqual(o.events[-1]['status'],'failed'); self.assertFalse(any(e['agent']=='QA Engineer' for e in o.events))
    def test_fake_live(self):
        c=Mock(); c.responses.create.return_value=SimpleNamespace(status='completed',output_text='answer',usage=SimpleNamespace(input_tokens=20,output_tokens=10)); p=OpenAIProvider(c,'test'); r=Orchestrator(provider=p).run('test'); self.assertEqual(c.responses.create.call_count,7); self.assertEqual(r['usage'],{'input_tokens':140,'output_tokens':70}); self.assertFalse(c.responses.create.call_args.kwargs['store']); self.assertEqual(c.responses.create.call_args.kwargs['tools'],[])
    def test_call_cap(self):
        c=Mock(); p=OpenAIProvider(c,'test',max_calls=1); c.responses.create.return_value=SimpleNamespace(status='completed',output_text='ok',usage=SimpleNamespace(input_tokens=1,output_tokens=1)); p.generate('Developer','test',{}); self.assertRaises(RuntimeError,p.generate,'Developer','test',{}); self.assertEqual(c.responses.create.call_count,1)
    def test_incomplete(self):
        c=Mock(); c.responses.create.return_value=SimpleNamespace(status='incomplete',output_text='partial'); self.assertRaises(RuntimeError,OpenAIProvider(c,'test').generate,'Developer','test',{})
    def test_gemini_fake_live(self):
        c=Mock()
        c.models.generate_content.return_value=SimpleNamespace(
            text='gemini answer',
            usage_metadata=SimpleNamespace(prompt_token_count=30,candidates_token_count=15)
        )
        p=GeminiProvider(c,'gemini-test')
        r=Orchestrator(provider=p).run('test')
        self.assertEqual(c.models.generate_content.call_count,7)
        self.assertEqual(r['usage'],{'input_tokens':210,'output_tokens':105})
        self.assertEqual(r['mode'],'gemini')
    def test_gemini_call_cap(self):
        c=Mock()
        c.models.generate_content.return_value=SimpleNamespace(
            text='ok',
            usage_metadata=SimpleNamespace(prompt_token_count=1,candidates_token_count=1)
        )
        p=GeminiProvider(c,'gemini-test',max_calls=1)
        p.generate('Developer','test',{})
        self.assertRaises(RuntimeError,p.generate,'Developer','test',{})
        self.assertEqual(c.models.generate_content.call_count,1)
    def test_gemini_empty_response(self):
        c=Mock()
        c.models.generate_content.return_value=SimpleNamespace(text='')
        self.assertRaises(RuntimeError,GeminiProvider(c,'gemini-test').generate,'Developer','test',{})
if __name__=='__main__': unittest.main()
