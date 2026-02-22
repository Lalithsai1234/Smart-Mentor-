import re


def parse_marks(text):
	roll_no = re.search(r"roll number (\d+)", text)
	marks = re.findall(r"(maths|physics|chemistry)\s(\d+)", text)

	return {
		"roll_no": int(roll_no.group(1)) if roll_no else None,
		"marks": {subject: int(score) for subject, score in marks},
	}
