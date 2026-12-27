"""Window: data sets, plots, dialog to open files, and actions with a simulated mouse."""

import os
import subprocess
import sys

import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.figure import Figure

from pyfabric import (
    Line, angle_between, circular_statistics, mean_orientation, project, read_lines, read_planes,
)
from pyfabric.gui.data import DataSet, read_data
from pyfabric.gui.plots import RoseOptions, StereonetOptions, draw_rose, draw_stereonet

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


def file(name):
    return os.path.join(DATA, name)


# Data sets, without the window


def test_change_and_undo():
    item = DataSet("a", "planes", [[120, 30], [118, 33]])
    item.set_value(0, 1, "35,5")
    assert item.data.dip[0] == 35.5 and item.changed
    item.add("N30E/30SE")
    assert (len(item), str(item.data[2])) == (3, "120/30")
    item.remove([0, 1])
    assert len(item) == 1
    for _ in range(3):
        item.undo()
    np.testing.assert_array_equal(item.values, [[120, 30], [118, 33]])
    assert not item.changed and not item.can_undo


@pytest.mark.parametrize("kind, text, message", [
    ("planes", "120/95", "dip must be between"), ("lines", "abc", "abc"),
    ("directions", "400", "azimuth must be between"), ("directions", "10 20", "write it as 45")])
def test_invalid_measurements_change_nothing(kind, text, message):
    item = DataSet("a", kind)
    with pytest.raises(ValueError, match=message):
        item.add(text)
    assert len(item) == 0 and not item.changed
    with pytest.raises(ValueError):
        DataSet("a", "planes", [[1, 2]]).set_value(0, 0, "x")


@pytest.mark.parametrize("kind, name, columns", [
    ("planes", "foliation.csv", {"dip_direction": "dip_direction", "dip": "dip"}),
    ("lines", "lineation.csv", {"trend": "trend", "plunge": "plunge"}),
    ("directions", "fractures.csv", {"azimuth": "strike"})])
@pytest.mark.parametrize("extension, decimal", [("csv", "."), ("csv", ","), ("xlsx", ".")])
def test_save_and_read_again(tmp_path, kind, name, columns, extension, decimal):
    item = read_data(file(name), kind, columns=columns)
    item.set_value(0, 0, "12.5")
    path = tmp_path / f"saved.{extension}"
    item.save(path, decimal)
    assert not item.changed and item.path == path
    keys = list(columns) if kind != "directions" else ["azimuth"]
    again = read_data(path, kind, columns={key: key for key in keys})
    np.testing.assert_allclose(again.values, item.values)
    item.undo()
    assert item.changed  # different from the saved file


def test_lengths_of_directions():
    item = DataSet("a", "directions", [[10, 2], [100, 1]])
    item.add("50 3")
    assert list(item.lengths) == [2, 1, 3] and item.columns == ("azimuth", "length")
    _, text = draw_rose(Figure(), [item], RoseOptions())
    assert str(circular_statistics([10, 100, 50], [2, 1, 3])) in text


# Plots, without the window


def test_results_are_those_of_pyfabric():
    item = read_data(file("foliation.csv"), "planes")
    net, text = draw_stereonet(Figure(), [item], item, StereonetOptions(
        contours=True, statistics=True, great_circles=True, confidence=95))
    assert str(mean_orientation(read_planes(file("foliation.csv")), 95)) in text
    assert "Maximum: 35.0 × at 120/27" in text
    strikes, text = draw_rose(Figure(), [item], RoseOptions(polar=True))
    assert str(circular_statistics(item.data.strike)) in text  # strikes are never polar


@pytest.mark.parametrize("options", [
    dict(projection="equal_angle", contours=True), dict(hemisphere="upper", statistics=True),
    dict(method="scalar_product", contours=True, style="floating"),
    dict(contours=True, levels=[2, 4], cell=2, style="steps"),
    dict(contours=True, levels=[4, 2]), dict(grid=10, degrees="clockwise", legend=False)])
@pytest.mark.parametrize("n", [0, 1, 2, 30])
def test_no_option_stops_the_plot(options, n):
    rng = np.random.default_rng(0)
    values = np.column_stack([rng.uniform(0, 360, n), rng.uniform(0, 90, n)])
    for kind in ("planes", "lines"):
        item = DataSet("a", kind, values)
        figure = Figure()
        net, _ = draw_stereonet(figure, [item], item, StereonetOptions(**options))
        assert figure.axes and net is not None
        draw_rose(figure, [item], RoseOptions(style="floating", interval=15))


# The window

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtWidgets  # noqa: E402

from pyfabric.gui.open_dialog import OpenDialog, guess  # noqa: E402
from pyfabric.gui.window import Window  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def window(app, monkeypatch):
    window = Window()
    window.errors, window.answer, window.questions = [], True, []

    def confirm(question):
        window.questions.append(question)
        return window.answer

    monkeypatch.setattr(window, "show_error", window.errors.append)
    monkeypatch.setattr(window, "_confirm", confirm)
    window.show()
    app.processEvents()
    yield window
    window.answer = True
    window.close()
    window.deleteLater()


def mouse(window, name, x, y, button=None):
    canvas = window.stereonet.canvas
    canvas.draw()
    px, py = window.net.ax.transData.transform((x, y))
    canvas.callbacks.process(name, MouseEvent(name, canvas, px, py, button=button))


@pytest.mark.parametrize("names, expected", [
    (["dip_direction", "dip"], ("planes", 0)), (["Strike", "Dip"], ("planes", 1)),
    (["strike", "dip", "side"], ("planes", 1)), (["Atitude"], ("planes", 2)),
    (["trend", "plunge"], ("lines", 0)), (["strike"], ("directions", 0)),
    (["azimuth", "length"], ("directions", 1)), (["a", "b"], ("planes", 0)),
    (["dip", "dip", "dip_direction"], ("planes", 0)), ([], ("planes", 0))])
def test_guess(names, expected):
    assert guess(names) == expected


@pytest.mark.parametrize("name, kind, n", [
    ("foliation.csv", "planes", 50), ("lineation.csv", "lines", 50),
    ("fractures.csv", "directions", 80)])
def test_open_a_known_file(app, name, kind, n):
    dialog = OpenDialog(file(name))
    dialog.accept()
    assert dialog.result() == dialog.DialogCode.Accepted
    assert (dialog.result_set.kind, len(dialog.result_set)) == (kind, n)


def test_open_a_file_with_other_names(app, tmp_path):
    path = tmp_path / "field.csv"
    path.write_text("Outcrop 12\nstation;az;incl;B\n1;120,5;30;x\n2;118;95;y\n3;125;28;z\n")
    dialog = OpenDialog(path)
    dialog.header.setValue(2)
    dialog.accept()
    assert dialog.result_set is None and "choose the column" in dialog.message.text()
    for key, title in (("dip_direction", "B: az"), ("dip", "C: incl")):
        dialog.columns[key].setCurrentText(title)
    dialog.accept()
    assert "row 4: dip must be between 0 and 90" in dialog.message.text()
    dialog.skip.setChecked(True)
    dialog.accept()
    np.testing.assert_allclose(dialog.result_set.values, [[120.5, 30], [125, 28]])
    assert len(dialog.notes) == 1


def test_open_strike_with_the_right_hand_rule(app, tmp_path):
    path = tmp_path / "field.xlsx"
    import pandas as pd
    pd.DataFrame({"Strike": [30, 40], "Dip": [30, 50]}).to_excel(path, index=False)
    dialog = OpenDialog(path)
    dialog.accept()
    assert dialog.result_set is None and "two planes" in dialog.message.text()
    dialog.right_hand.setChecked(True)
    dialog.accept()
    np.testing.assert_allclose(dialog.result_set.values, [[120, 30], [130, 50]])


def test_excel_without_names_and_gon(app, tmp_path):
    import pandas as pd
    path = tmp_path / "field.xlsx"
    pd.DataFrame([[100, 50], [200, 20]]).to_excel(path, index=False, header=False)
    dialog = OpenDialog(path)
    dialog.header.setValue(0)
    dialog.kind.setCurrentIndex(dialog.kind.findData("lines"))
    dialog.columns["trend"].setCurrentIndex(1)
    dialog.columns["plunge"].setCurrentIndex(2)
    dialog.unit.setCurrentIndex(1)
    np.testing.assert_allclose(dialog.load().values, [[90, 45], [180, 18]])


def test_damaged_file_gives_a_message(window, tmp_path):
    path = tmp_path / "bad.xlsx"
    path.write_text("not a spreadsheet")
    window.open(path)
    assert len(window.errors) == 1 and "bad.xlsx" in window.errors[0]


@pytest.mark.parametrize("projection", [
    "equal_area", "equal_angle", "orthographic", "kavraiskii"])
@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
def test_click_gives_the_orientation(window, projection, hemisphere):
    controls = window.stereonet_panel.controls
    controls["projection"].setCurrentIndex(controls["projection"].findData(projection))
    controls["hemisphere"].setCurrentIndex(controls["hemisphere"].findData(hemisphere))
    line = Line(210, 25)
    x, y = project(line, projection, hemisphere)
    mouse(window, "motion_notify_event", x, y)
    assert "Line 210/25" in window.position.text() and "030/65" in window.position.text()
    mouse(window, "button_press_event", x, y, 1)
    assert angle_between(window.clicked, line) < 0.01
    great_circle = window._clicked_artists[1]
    middle = project(Line(30, 65), projection, hemisphere)
    points = great_circle.get_xydata()
    assert np.nanmin(np.hypot(*(points - np.array(middle)).T)) < 0.02
    count = len(window.net.ax.get_children())
    mouse(window, "button_press_event", 0, 0, 1)
    assert len(window.net.ax.get_children()) == count  # the first click was erased
    window.clear_click()
    assert window.clicked is None and not window._clicked_artists


def test_clicks_that_do_not_count(window):
    mouse(window, "button_press_event", 0.9, 0.9, 1)  # outside the net
    mouse(window, "button_press_event", 0, 0, 3)  # other button
    window.stereonet.toolbar.zoom()
    mouse(window, "button_press_event", 0, 0, 1)
    assert window.clicked is None
    window.stereonet.toolbar.zoom()
    mouse(window, "motion_notify_event", 0.9, 0.9)
    assert window.position.text() == ""


def test_edit_in_the_table(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    model, item = window.table, window.selected
    before = window.results.toPlainText()
    assert model.setData(model.index(0, 1), "80")
    assert item.values[0, 1] == 80 and window.results.toPlainText() != before
    assert "*" in window.list.item(0).text()
    assert not model.setData(model.index(0, 1), "95")
    assert "between 0 and 90" in window.statusBar().currentMessage()
    window.undo_action.trigger()
    assert window.results.toPlainText() == before and "*" not in window.list.item(0).text()
    window.view.selectRow(3)
    window.remove_action.trigger()
    assert len(item) == 49 and model.rowCount() == 49


def test_type_measurements(window):
    window.new_set("lines")
    for text in ("210/25", "S30W/25", "wrong", "200/30,5"):
        window.entry.setText(text)
        window.entry.returnPressed.emit()
        assert window.entry.text() == ("wrong" if text == "wrong" else "")
    np.testing.assert_allclose(window.selected.values, [[210, 25], [210, 25], [200, 30.5]])


def test_several_data_sets(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    window.add_set(read_data(file("lineation.csv"), "lines"))
    colors = {item.color for item in window.sets}
    labels = window.net.ax.get_legend_handles_labels()[1]
    assert len(colors) == 2 and len(labels) == 2
    window.list.item(0).setCheckState(QtCore.Qt.CheckState.Unchecked)
    assert len(window.net.ax.get_legend_handles_labels()[1]) == 1
    window.list.setCurrentRow(0)
    assert window.results.toPlainText().startswith("foliation")
    window.add_set(read_data(file("fractures.csv"), "directions"))
    assert window.tabs.currentWidget() is window.rose
    assert "directions, n = 80" in window.results.toPlainText()
    for _ in range(3):
        window.close_action.trigger()
    assert not window.sets and window.table.rowCount() == 0


def test_check_marks_control_both_plots(window):
    """An unchecked data set disappears, even if it is the selected one."""
    for name, kind in (("fold", "planes"), ("lineation", "lines"), ("fractures", "directions")):
        window.add_set(read_data(file(f"{name}.csv"), kind))

    def check(row, value):
        state = QtCore.Qt.CheckState
        window.list.item(row).setCheckState(state.Checked if value else state.Unchecked)

    text = window.results.toPlainText
    assert len(window.rose.figure.axes) == 3
    assert all(name in text() for name in ("fold", "lineation", "fractures"))
    check(2, False)  # fractures is still selected
    assert len(window.rose.figure.axes) == 2 and "fractures" not in text()
    check(0, False)
    check(1, False)
    assert not window.rose.figure.axes and "Check the data" in text()
    window.tabs.setCurrentWidget(window.stereonet)
    window.list.setCurrentRow(0)
    window.stereonet_panel.controls["contours"].setChecked(True)
    window.stereonet_panel.controls["statistics"].setChecked(True)
    assert not window.net.ax.get_legend_handles_labels()[0] and "Check the data" in text()
    check(0, True)
    assert "Maximum" in text() and window.net.ax.get_legend_handles_labels()[0]
    window.list.setCurrentRow(2)
    assert "rose diagram" in text()


def test_options_of_the_panel(window):
    window.add_set(read_data(file("fold.csv"), "planes"))
    panel = window.stereonet_panel
    assert not panel.controls["method"].isEnabled()
    panel.controls["contours"].setChecked(True)
    assert "Maximum" in window.results.toPlainText() and panel.controls["method"].isEnabled()
    panel.levels.setText("2; 4,5")
    panel.levels.editingFinished.emit()
    assert "Levels (%): 2.0, 4.5" in window.results.toPlainText()
    panel.levels.setText("a")
    panel.levels.editingFinished.emit()
    assert panel.options.levels == [2, 4.5]
    panel.controls["projection"].setCurrentIndex(1)
    assert not panel.controls["contours"].isEnabled()
    assert "Maximum" not in window.results.toPlainText()


def test_original_file_is_not_replaced_without_asking(window, tmp_path):
    path = tmp_path / "field.csv"
    text = "station,trend,plunge\nA1,210,25\nA2,200,30\n"
    path.write_text(text)
    window.add_set(read_data(path, "lines"))
    window.selected.set_value(0, 1, "26")
    window.answer = False
    window.save_data(path)
    assert path.read_text() == text and "other columns" in window.questions[0]
    window.save_data(tmp_path / "other.csv")
    assert len(window.questions) == 1 and not window.errors
    assert read_lines(tmp_path / "other.csv").plunge[0] == 26
    window.save_data(tmp_path / "missing" / "other.csv")
    assert len(window.errors) == 1


def test_changes_are_not_lost_when_closing(window):
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    window.selected.add("110/20")
    window.answer = False
    window.close_action.trigger()
    assert len(window.sets) == 1
    assert not window.close() and len(window.questions) == 2


@pytest.mark.parametrize("extension", ["png", "svg", "pdf"])
def test_save_figure(window, tmp_path, extension):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    path = tmp_path / f"figure.{extension}"
    window.save_figure(path)
    assert path.stat().st_size > 5000 and not window.errors
    window.save_figure(tmp_path / "figure.xyz")
    assert len(window.errors) == 1


def test_message_without_pyside(tmp_path):
    code = ("import sys; sys.modules['PySide6'] = None\n"
            "from pyfabric.gui.__main__ import main\nmain()")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            cwd=os.path.join(DATA, ".."))
    assert result.returncode == 1 and "requirements-gui.txt" in result.stderr


def test_core_does_not_need_the_window():
    code = "import sys, pyfabric, pyfabric.gui.plots; assert 'PySide6' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True, cwd=os.path.join(DATA, ".."))
