" Run only with a fresh Vim in an empty temporary working directory.
" A toy string expression tests :set parsing, without personal settings or files.
set nomore
let failure = ''
try
  set titlestring=%{repeat('xy', 3)}
catch
  let failure = v:exception
endtry
call assert_match('E518:', failure)
set titlestring=%{repeat('xy',3)}
call assert_equal("%{repeat('xy',3)}", &titlestring)
call assert_equal('xyxyxy', eval(strpart(&titlestring,2,strlen(&titlestring)-3)))
set titlestring=%{repeat('xy',\ 3)}
call assert_equal("%{repeat('xy', 3)}", &titlestring)
call assert_equal('xyxyxy', eval(strpart(&titlestring,2,strlen(&titlestring)-3)))
if !empty(v:errors)
  call writefile(v:errors,'test.log')
  cquit
endif
call writefile([failure, 'PASS. Compact and escaped forms both evaluate to xyxyxy.'], 'test.log')
qa!
