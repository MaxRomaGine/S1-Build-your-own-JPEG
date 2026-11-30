import numpy as np


class RLE:
    def encode(self, values):
        values = list(values)

        if not values:
            return []

        result = []
        current = int(values[0])
        count = 1

        for value in values[1:]:
            value = int(value)

            if value == current:
                count += 1
            else:
                result.append((current, count))
                current = value
                count = 1

        result.append((current, count))

        return result

    def decode(self, encoded):
        result = []

        for value, count in encoded:
            if (
                isinstance(count, bool)
                or not isinstance(count, (int, np.integer))
                or count <= 0
            ):
                raise ValueError("RLE counts must be positive integers")

            result.extend([int(value)] * count)

        return result
