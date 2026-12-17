from pathlib import Path
from streamlit.testing.v1 import AppTest

def test_streamlit():
    app = AppTest.from_file(str(Path(__file__).parents[1]/"app.py"),default_timeout=60).run()
    assert not app.exception and not app.error
    app.button[-1].click().run()
    assert not app.exception and not app.error
    assert app.metric[-1].value=="+116.3373"
    lock = next(x for x in app.checkbox if x.label=="Giữ D kỳ cơ sở")
    lock.check().run()
    app.button[-1].click().run()
    assert "ERR_D_INCOMPATIBLE" in app.error[0].value
    app.button[1].click().run()
    app.button[-1].click().run()
    assert app.metric[-1].value=="+0.0000"
    for label in app.selectbox[0].options[1:3]:
        app.selectbox[0].select(label).run()
        app.button[-1].click().run()
        assert not app.exception and not app.error and app.metric

def test_change_and_mix():
    app = AppTest.from_file(str(Path(__file__).parents[1]/"app.py"),default_timeout=60).run()
    app.radio[0].set_value("delta_B").run()
    next(x for x in app.number_input if x.label.startswith("N1")).set_value(-5.).run()
    app.button[-1].click().run()
    assert app.metric[0].value=="-5.0000"
    app.radio[0].set_value("T1").run()
    next(x for x in app.number_input if x.label=="Tiêu dùng").set_value(200.).run()
    app.button[-1].click().run()
    assert app.metric[0].value=="+50.0000"
    app.radio[0].set_value("F1").run()
    app.button[-1].click().run()
    assert app.metric[0].value=="+0.0000"

def manual_app(n,kind):
    app = AppTest.from_file(str(Path(__file__).parents[1]/"app.py"),default_timeout=60).run()
    app.session_state["source"]="Nhập tay"
    app.run()
    app.number_input(key="entry_n").set_value(n)
    app.selectbox(key="entry_kind").select(kind)
    app.run()
    assert not app.error and not app.exception
    return app

def set_grid(app,suffix,rows):
    key = next(x.key for x in app.dataframe if x.key and x.key.endswith(suffix))
    app.session_state[key] = dict(edited_rows=dict(enumerate(rows)),added_rows=[],deleted_rows=[])

def test_enter_from_scratch():
    app = manual_app(2,"aggregate")
    app.button(key="verify").click().run()
    assert "hàng Ngành 1" in app.error[0].value
    def enter():
        set_grid(app,"Z",[{"N1":10,"N2":10},{"N1":20,"N2":20}])
        set_grid(app,"totals",[{"B0":80},{"B0":60}])
        set_grid(app,"costs",[{"imports":0,"value_added":70},{"imports":10,"value_added":60}])
    enter()
    app.button(key="verify").click().run()
    assert not app.error and not app.exception and app.success
    assert app.dataframe[4].value["Kết quả"].tolist()==[100,100]
    # AppTest không gửi lại các chỉnh sửa data_editor như trình duyệt khi bấm nút khác.
    enter()
    next(x for x in app.number_input if x.label=="N1 · Ngành 1").set_value(90.).run()
    enter()
    app.button[-1].click().run()
    assert not app.error and app.metric[0].value=="+10.0000"
    assert len(app.get("download_button"))>=4
    enter()
    set_grid(app,"totals",[{"B0":81},{"B0":60}])
    app.run()
    assert not app.metric

def test_enter_coefficients():
    app = manual_app(1,"coefficients")
    set_grid(app,"A",[{"N1":.2}])
    set_grid(app,"totals",[{"B0":8}])
    app.button(key="verify").click().run()
    assert not app.error and app.success
    set_grid(app,"A",[{"N1":.2}])
    set_grid(app,"totals",[{"B0":8}])
    app.button[-1].click().run()
    assert app.metric[-1].value=="+0.0000"


def test_manual_table_3_1(table):
    app = manual_app(3,"detailed")
    next(x for x in app.checkbox if x.label.startswith("Có số liệu tiêu dùng")).check().run()
    set_grid(app,"Z",[dict(zip(["N1","N2","N3"],row)) for row in table["Z"]])
    set_grid(app,"F0",[dict(zip(["consumption","investment","exports"],row)) for row in table["F0"]])
    set_grid(app,"costs",[{k:v[i] for k,v in table["costs"].items() if k!="kind"} for i in range(3)])
    app.button(key="verify").click().run()
    assert not app.error and not app.exception and app.success
    log = next(x.value for x in app.dataframe if "Kết quả" in x.value.columns)
    assert log["Kết quả"].tolist()==table["B0"]+table["X0"]


def test_step4_explanations_follow_plan_and_selections():
    app = AppTest.from_file(str(Path(__file__).parents[1]/"app.py"),default_timeout=60).run()
    app.button[-1].click().run()
    def body():
        assert not app.exception and not app.error
        return "\n".join(x.proto.body for x in app.get("html") if "impact-" in x.proto.body)
    assert 'aria-label="Số nhân sản lượng"' in body()
    assert "Nhu cầu cuối cùng tăng 30, nhu cầu trung gian tăng 11.6337" in body()
    assert "+116.3373" in body() and "+46.3373" in body()
    assert "0.1594 đơn vị phục vụ sản xuất" in body()
    next(x for x in app.selectbox if x.label.startswith("Cột ·")).select(2)
    next(x for x in app.selectbox if x.label.startswith("Hàng ·")).select(1)
    app.run()
    assert "Hàng N2 · Cột N3" in body() and "tăng 0.3338 đơn vị" in body()
    assert "tăng 184.45" in body()
    assert app.metric[-1].value=="+116.3373"
    next(x for x in app.selectbox if x.label.startswith("Chọn ngành để xem cách")).select(2).run()
    assert "Nhu cầu cuối cùng tăng 20, nhu cầu trung gian tăng 17.4616" in body()
    app.radio[0].set_value("delta_B").run()
    app.button[-1].click().run()
    assert "Tổng sản lượng <strong>không đổi" in body()
    next(x for x in app.number_input if x.label.startswith("N1")).set_value(-5.).run()
    app.button[-1].click().run()
    assert "Tổng sản lượng <strong>giảm" in body() and "Nhu cầu cuối cùng không đổi" in body()
    assert "Hàng N2 · Cột N3" in body()
    assert "Ngành 3</strong> · Nhu cầu cuối cùng không đổi" in body()
