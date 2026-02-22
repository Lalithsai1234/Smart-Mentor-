def calculate_sgpa(marks):
	total = sum(marks.values())
	return round(total / len(marks) / 10, 2)
