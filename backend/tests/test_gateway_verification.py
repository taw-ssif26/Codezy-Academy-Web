import httpx
from app.services.payment_verification import ssl_signature_valid,validate_ssl_result,validate_bkash_result,ssl_validate_remote

def test_ssl_reference_signature_vector_and_tamper():
    # Exact provider-library public sample, including empty values.
    form={'tran_id':'5E121A0D01F92','val_id':'200105225826116qFnATY9sHIwo','amount':'10.00','card_type':'VISA-Dutch Bangla','store_amount':'9.75','card_no':'418117XXXXXX6675','bank_tran_id':'200105225825DBgSoRGLvczhFjj','status':'VALID','tran_date':'2020-01-05 22:58:24','currency':'BDT','card_issuer':'TRUST BANK, LTD.','card_brand':'VISA','card_issuer_country':'Bangladesh','card_issuer_country_code':'BD','store_id':'test_testemi','currency_type':'BDT','currency_amount':'10.00','currency_rate':'1.0000','base_fair':'0.00','value_a':'','value_b':'','value_c':'','value_d':'','risk_level':'0','risk_title':'Safe'}
    # Independently assembled protocol example; hash outside production helper.
    import hashlib
    fields=sorted(form);form['verify_key']=','.join(fields)
    pairs={k:form[k] for k in fields};pairs['store_passwd']=hashlib.md5(b'test-password',usedforsecurity=False).hexdigest()
    form['verify_sign']=hashlib.md5('&'.join(f'{k}={pairs[k]}' for k in sorted(pairs)).encode(),usedforsecurity=False).hexdigest()
    assert ssl_signature_valid(form,'test-password')
    assert not ssl_signature_valid({**form,'tran_id':'other'},'test-password')
    assert not ssl_signature_valid({**form,'verify_key':'amount'},'test-password')

def test_authoritative_payment_match_requires_all_fields():
    ssl={'status':'VALID','tran_id':'t1','val_id':'v1','currency_type':'BDT','currency_amount':'100.00','risk_level':'0'}
    assert validate_ssl_result(ssl,'t1','v1',10000)
    for changes in ({'risk_level':'1'},{'tran_id':'t2'},{'currency_amount':'1'},{'status':'FAILED'},{'currency_type':'USD'},{'val_id':'v2'}):assert not validate_ssl_result({**ssl,**changes},'t1','v1',10000)
    bk={'transactionStatus':'Completed','paymentId':'p1','merchantInvoiceNumber':'i1','currency':'BDT','intent':'sale','amount':'100.00','trxId':'trx'}
    assert validate_bkash_result(bk,'p1','i1',10000)
    for changes in ({'paymentId':'bad'},{'amount':'0'},{'merchantInvoiceNumber':'bad'},{'transactionStatus':'Initiated'},{'trxId':''}):assert not validate_bkash_result({**bk,**changes},'p1','i1',10000)

def test_ssl_validation_calls_official_sandbox_server():
    def handler(request):
        assert request.url.host=='sandbox.sslcommerz.com' and request.url.params['val_id']=='test-id'
        return httpx.Response(200,json={'status':'VALID'})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert ssl_validate_remote(sandbox=True,store_id='store',store_password='secret',validation_id='test-id',client=client)['status']=='VALID'
