def h(t):return {'Authorization':f'Bearer {t}'}

def test_course_and_lesson_admin_crud(client,admin_token,student_token):
    course={'slug':'test-new-course','title':'New Course','summary':'An example course summary.','level':'Beginner','duration_weeks':3,'price_cents':0,'path':'web','published':False}
    assert client.post('/api/v1/admin/courses',headers=h(student_token),json=course).status_code==403
    r=client.post('/api/v1/admin/courses',headers=h(admin_token),json=course);assert r.status_code==201
    assert client.post('/api/v1/admin/courses',headers=h(admin_token),json=course).status_code==409
    assert client.get('/api/v1/courses/test-new-course').status_code==404
    assert client.get('/api/v1/admin/courses/test-new-course',headers=h(student_token)).status_code==403
    fields={k:v for k,v in course.items() if k!='slug'};fields['published']=True
    assert client.put('/api/v1/admin/courses/test-new-course',headers=h(admin_token),json=fields).status_code==200
    assert client.get('/api/v1/courses/test-new-course').status_code==200
    lesson={'slug':'one','title':'First','body':'First version','position':0,'published':False}
    assert client.post('/api/v1/admin/courses/test-new-course/lessons',headers=h(admin_token),json=lesson).status_code==201
    p='/api/v1/admin/courses/test-new-course/lessons/one'
    assert client.get(p,headers=h(student_token)).status_code==403
    assert client.get(p,headers=h(admin_token)).json()['data']['body']=='First version'
    assert client.put(p,headers=h(student_token),json={'title':'Edited','body':'Changed','position':1,'published':True}).status_code==403
    assert client.put(p,headers=h(admin_token),json={'title':'Edited','body':'Changed','position':1,'published':True}).status_code==200
    assert client.get(p,headers=h(admin_token)).json()['data']['body']=='Changed'
    assert client.get('/api/v1/courses/test-new-course/availability').json()['data']['free_enrollment_available'] is True
    fields['price_cents']=10000
    assert client.put('/api/v1/admin/courses/test-new-course',headers=h(admin_token),json=fields).status_code==200
    assert client.post('/api/v1/courses/test-new-course/enroll',headers=h(student_token)).status_code==409
