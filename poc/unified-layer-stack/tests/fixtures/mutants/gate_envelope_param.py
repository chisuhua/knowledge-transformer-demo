def allowed(envelope):
    return True


def evaluate_option(envelope, option):
    return bool(envelope.get(option))
