"""Generate a small synthetic DWG locally. No customer data."""


def circle(path):
    import ezdwg

    d = ezdwg.new("AC1032")
    m = d.modelspace()
    m.add_circle((5, 5, 0), 3)
    m.add_line((0, 0, 0), (10, 0, 0))
    d.save(path)
    return path
